from datetime import datetime
from decimal import Decimal
import json
from secrets import token_hex
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload
from app.db.session import get_db
from app.models import Book, User, CartItem, Order, OrderItem, StockMovement, Promotion, PromotionUse
from app.models.delivery import PickupPoint
from app.api.deps import get_current_user, require_roles
from app.schemas.orders import CartAdd, CartUpdate, CheckoutRequest, OrderStatusUpdate
from app.services.delivery import get_delivery_settings, calculate_delivery_quote

router = APIRouter(prefix="/orders", tags=["orders"])
MANAGERS = Depends(require_roles("admin", "manager"))

@router.get("/cart")
def get_cart(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(CartItem).options(selectinload(CartItem.book)).filter(CartItem.user_id == user.id).all()
    items=[]; subtotal=Decimal("0.00")
    for row in rows:
        total=Decimal(str(row.book.price))*row.quantity; subtotal+=total
        items.append({"id":row.id,"book_id":row.book_id,"quantity":row.quantity,"book":row.book,"line_total":total})
    return {"items":items,"item_count":sum(x.quantity for x in rows),"subtotal":subtotal}

@router.post("/cart/items", status_code=201)
def add_cart_item(payload: CartAdd, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    book=db.query(Book).filter(Book.id==payload.book_id,Book.is_active.is_(True)).first()
    if not book: raise HTTPException(404,"Book not found or unavailable")
    existing=db.query(CartItem).filter(CartItem.user_id==user.id,CartItem.book_id==book.id).first()
    qty=(existing.quantity if existing else 0)+payload.quantity
    if qty>book.stock_quantity: raise HTTPException(409,"Requested quantity exceeds available stock")
    if existing: existing.quantity=qty
    else: db.add(CartItem(user_id=user.id,book_id=book.id,quantity=payload.quantity))
    db.commit(); return get_cart(db,user)

@router.patch("/cart/items/{item_id}")
def update_cart_item(item_id:int,payload:CartUpdate,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    row=db.query(CartItem).options(selectinload(CartItem.book)).filter(CartItem.id==item_id,CartItem.user_id==user.id).first()
    if not row: raise HTTPException(404,"Cart item not found")
    if not row.book.is_active: raise HTTPException(409,"Book is unavailable")
    if payload.quantity>row.book.stock_quantity: raise HTTPException(409,"Requested quantity exceeds available stock")
    row.quantity=payload.quantity; db.commit(); return get_cart(db,user)

@router.delete("/cart/items/{item_id}")
def delete_cart_item(item_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    row=db.query(CartItem).filter(CartItem.id==item_id,CartItem.user_id==user.id).first()
    if not row: raise HTTPException(404,"Cart item not found")
    db.delete(row); db.commit(); return get_cart(db,user)

@router.delete("/cart")
def clear_cart(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    db.query(CartItem).filter(CartItem.user_id==user.id).delete(synchronize_session=False); db.commit()
    return {"cleared":True}

@router.post("/checkout",status_code=201)
def checkout(payload:CheckoutRequest,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    cart=db.query(CartItem).options(selectinload(CartItem.book)).filter(CartItem.user_id==user.id).all()
    if not cart: raise HTTPException(400,"Cart is empty")
    # Validate all stock and availability before modifying anything.
    for row in cart:
        if not row.book.is_active: raise HTTPException(409,f"Book unavailable: {row.book.title}")
        if row.quantity>row.book.stock_quantity: raise HTTPException(409,f"Insufficient stock: {row.book.title}")
    subtotal=sum((Decimal(str(row.book.price))*row.quantity for row in cart),Decimal("0.00"))
    discount=Decimal("0.00"); promo=None
    if payload.promo_code:
        promo=db.query(Promotion).filter(Promotion.code==payload.promo_code.strip().upper()).first()
        now=datetime.utcnow()
        if not promo or not promo.is_active: raise HTTPException(400,"Promotion code is invalid")
        if promo.starts_at and now<promo.starts_at: raise HTTPException(400,"Promotion has not started")
        if promo.ends_at and now>promo.ends_at: raise HTTPException(400,"Promotion has expired")
        if subtotal<Decimal(str(promo.minimum_order)): raise HTTPException(400,"Minimum order for promotion is not met")
        if promo.max_uses is not None and promo.uses_count>=promo.max_uses: raise HTTPException(400,"Promotion usage limit reached")
        discount=(subtotal*Decimal(str(promo.discount_value))/Decimal(100) if promo.discount_type=="percent" else min(subtotal,Decimal(str(promo.discount_value))))
        discount=discount.quantize(Decimal("0.01"))
    delivery_fee=Decimal("0.00")
    authoritative_distance=None
    authoritative_duration=None
    authoritative_geometry=None
    authoritative_route_source=None
    authoritative_zone_name=None
    selected_pickup = None
    if payload.delivery_method == "pickup" and payload.pickup_point_id is not None:
        selected_pickup = db.query(PickupPoint).filter(PickupPoint.id == payload.pickup_point_id, PickupPoint.is_active.is_(True)).first()
        if not selected_pickup: raise HTTPException(422, detail="Выбранный пункт выдачи недоступен")
    if payload.delivery_method == "courier":
        if payload.delivery_latitude is None or payload.delivery_longitude is None:
            raise HTTPException(422, detail="Для курьерской доставки выберите координаты на карте")
        delivery_settings=get_delivery_settings(db)
        server_quote=calculate_delivery_quote(delivery_settings, payload.delivery_latitude, payload.delivery_longitude, subtotal)
        if not server_quote.get("available"):
            raise HTTPException(422, detail=server_quote.get("message") or "Доставка недоступна")
        delivery_fee=Decimal(str(server_quote["fee"])).quantize(Decimal("0.01"))
        authoritative_distance=Decimal(str(server_quote["distance_km"])).quantize(Decimal("0.001"))
        authoritative_duration=server_quote.get("duration_minutes")
        authoritative_geometry=json.dumps(server_quote.get("route_geometry"), ensure_ascii=False) if server_quote.get("route_geometry") else None
        authoritative_route_source=server_quote.get("route_source")
        authoritative_zone_name=server_quote.get("zone_name")
    total=subtotal-discount+delivery_fee
    order=Order(order_number="BS-" + datetime.utcnow().strftime("%y%m%d") + "-" + token_hex(3).upper(),user_id=user.id,
        status="new",delivery_method=payload.delivery_method,pickup_point_id=selected_pickup.id if selected_pickup else None,subtotal=subtotal,total=total,delivery_fee=delivery_fee,delivery_distance_km=authoritative_distance,delivery_duration_minutes=authoritative_duration,delivery_route_geometry=authoritative_geometry,delivery_route_source=authoritative_route_source,delivery_zone_name=authoritative_zone_name,delivery_latitude=payload.delivery_latitude if payload.delivery_method == "courier" else None,delivery_longitude=payload.delivery_longitude if payload.delivery_method == "courier" else None,delivery_origin_latitude=delivery_settings.get("origin_latitude") if payload.delivery_method == "courier" else None,delivery_origin_longitude=delivery_settings.get("origin_longitude") if payload.delivery_method == "courier" else None,discount_amount=discount,promotion_code=promo.code if promo else None,
        customer_name=payload.customer_name,phone=payload.phone,email=payload.email,
        delivery_address=selected_pickup.address if selected_pickup else payload.delivery_address,comment=payload.comment,payment_method=payload.payment_method)
    db.add(order); db.flush()
    for row in cart:
        book=row.book; book.stock_quantity-=row.quantity
        db.add(OrderItem(order_id=order.id,book_id=book.id,title_snapshot=book.title,isbn_snapshot=book.isbn,
            price_snapshot=book.price,quantity=row.quantity,line_total=Decimal(str(book.price))*row.quantity))
        db.add(StockMovement(book_id=book.id,delta=-row.quantity,resulting_stock=book.stock_quantity,
            reason=f"Order reservation {order.order_number}",user_id=user.id))
    db.query(CartItem).filter(CartItem.user_id==user.id).delete(synchronize_session=False)
    if promo:
        promo.uses_count+=1
        db.add(PromotionUse(promotion_id=promo.id,user_id=user.id,order_id=order.id,discount_amount=discount))
    db.commit()
    return db.query(Order).options(selectinload(Order.items)).filter(Order.id==order.id).first()

@router.get("")
def list_orders(status:str|None=None,page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
                db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    is_manager=bool({r.name for r in user.roles}.intersection({"admin","manager"}))
    q=db.query(Order).options(selectinload(Order.items))
    if not is_manager: q=q.filter(Order.user_id==user.id)
    if status: q=q.filter(Order.status==status)
    total=q.count(); rows=q.order_by(Order.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()
    return {"items":rows,"total":total,"page":page,"page_size":page_size,"pages":(total+page_size-1)//page_size}

@router.get("/{order_id}")
def get_order(order_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    order=db.query(Order).options(selectinload(Order.items)).filter(Order.id==order_id).first()
    if not order: raise HTTPException(404,"Order not found")
    if order.user_id!=user.id and not {r.name for r in user.roles}.intersection({"admin","manager"}): raise HTTPException(403,"Forbidden")
    return order

@router.patch("/{order_id}/status")
def manager_update_status(order_id:int,payload:OrderStatusUpdate,db:Session=Depends(get_db),user:User=MANAGERS):
    order=db.query(Order).options(selectinload(Order.items)).filter(Order.id==order_id).first()
    if not order: raise HTTPException(404,"Order not found")
    old=order.status; new=payload.status
    transitions={"new":{"confirmed","cancelled"},"confirmed":{"processing","cancelled"},"processing":{"shipped","cancelled"},"shipped":{"completed"},"completed":set(),"cancelled":set()}
    if new not in transitions.get(old,set()): raise HTTPException(409,f"Invalid status transition: {old} -> {new}")
    if new=="cancelled":
        for item in order.items:
            if item.book_id:
                book=db.query(Book).filter(Book.id==item.book_id).first()
                if book:
                    book.stock_quantity+=item.quantity
                    db.add(StockMovement(book_id=book.id,delta=item.quantity,resulting_stock=book.stock_quantity,
                        reason=f"Order cancellation {order.order_number}",user_id=user.id))
    order.status=new; db.commit(); return db.query(Order).options(selectinload(Order.items)).filter(Order.id==order.id).first()

@router.post("/{order_id}/cancel")
def customer_cancel(order_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    order=db.query(Order).options(selectinload(Order.items)).filter(Order.id==order_id,Order.user_id==user.id).first()
    if not order: raise HTTPException(404,"Order not found")
    if order.status!="new": raise HTTPException(409,"Only new orders can be cancelled by customer")
    for item in order.items:
        if item.book_id:
            book=db.query(Book).filter(Book.id==item.book_id).first()
            if book:
                book.stock_quantity+=item.quantity
                db.add(StockMovement(book_id=book.id,delta=item.quantity,resulting_stock=book.stock_quantity,
                    reason=f"Customer cancellation {order.order_number}",user_id=user.id))
    order.status="cancelled"; db.commit(); return {"id":order.id,"status":order.status}
