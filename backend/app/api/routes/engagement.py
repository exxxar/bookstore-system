from datetime import datetime
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, selectinload
from app.db.session import get_db
from app.api.deps import get_current_user, require_roles
from app.models import Book, User, Favorite, Review, Promotion, PromotionUse, Collection, CollectionBook, Order, OrderItem

router=APIRouter(tags=["engagement"])
MANAGERS=Depends(require_roles("admin","manager"))

class ReviewCreate(BaseModel):
    rating:int=Field(ge=1,le=5)
    title:str|None=Field(default=None,max_length=200)
    body:str=Field(min_length=10,max_length=5000)
class ReviewModerate(BaseModel):
    status:str=Field(pattern="^(pending|approved|rejected)$")
class PromotionCreate(BaseModel):
    code:str=Field(min_length=3,max_length=50)
    description:str|None=None
    discount_type:str=Field(pattern="^(percent|fixed)$")
    discount_value:Decimal=Field(gt=0)
    minimum_order:Decimal=Field(default=0,ge=0)
    max_uses:int|None=Field(default=None,ge=1)
    starts_at:datetime|None=None
    ends_at:datetime|None=None
    is_active:bool=True
class CollectionCreate(BaseModel):
    title:str=Field(min_length=2,max_length=200)
    slug:str=Field(min_length=2,max_length=220)
    description:str|None=None
    cover_url:str|None=None
    is_active:bool=True
    sort_order:int=0
class CollectionBooks(BaseModel):
    book_ids:list[int]

class CollectionUpdate(BaseModel):
    title:str|None=Field(default=None,min_length=2,max_length=200)
    slug:str|None=Field(default=None,min_length=2,max_length=220)
    description:str|None=None
    cover_url:str|None=None
    is_active:bool|None=None
    sort_order:int|None=None

def is_manager(user): return bool({r.name for r in user.roles}.intersection({"admin","manager"}))

def review_dict(row):
    author=row.user
    return {"id":row.id,"book_id":row.book_id,"user_id":row.user_id,"rating":row.rating,"title":row.title,
            "body":row.body,"status":row.status,"verified_purchase":row.verified_purchase,"created_at":row.created_at,
            "updated_at":row.updated_at,"author":{"id":author.id,"first_name":author.first_name,"last_name":author.last_name} if author else None}

@router.get("/favorites")
def favorites(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    rows=db.query(Favorite).options(selectinload(Favorite.book)).filter(Favorite.user_id==user.id).order_by(Favorite.created_at.desc()).all()
    return {"items":[{"id":x.id,"book":x.book,"created_at":x.created_at} for x in rows],"total":len(rows)}
@router.post("/favorites/{book_id}",status_code=201)
def add_favorite(book_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    book=db.query(Book).filter(Book.id==book_id,Book.is_active.is_(True)).first()
    if not book: raise HTTPException(404,"Book not found")
    existing=db.query(Favorite).filter_by(user_id=user.id,book_id=book_id).first()
    if not existing: db.add(Favorite(user_id=user.id,book_id=book_id)); db.commit()
    return {"saved":True,"book_id":book_id}
@router.delete("/favorites/{book_id}")
def remove_favorite(book_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    row=db.query(Favorite).filter_by(user_id=user.id,book_id=book_id).first()
    if row: db.delete(row); db.commit()
    return {"saved":False,"book_id":book_id}

@router.get("/catalog/books/{book_id}/reviews")
def book_reviews(book_id:int,db:Session=Depends(get_db),page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100)):
    book=db.query(Book).filter(Book.id==book_id,Book.is_active.is_(True)).first()
    if not book: raise HTTPException(404,"Book not found")
    q=db.query(Review).options(selectinload(Review.user)).filter(Review.book_id==book_id,Review.status=="approved")
    total=q.count(); items=q.order_by(Review.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()
    avg=db.query(Review.rating).filter(Review.book_id==book_id,Review.status=="approved")
    ratings=[r[0] for r in avg.all()]
    return {"items":[review_dict(x) for x in items],"total":total,"page":page,"page_size":page_size,"average_rating":round(sum(ratings)/len(ratings),2) if ratings else None,"rating_count":len(ratings)}
@router.post("/catalog/books/{book_id}/reviews",status_code=201)
def create_review(book_id:int,payload:ReviewCreate,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    book=db.query(Book).filter(Book.id==book_id,Book.is_active.is_(True)).first()
    if not book: raise HTTPException(404,"Book not found")
    if db.query(Review).filter_by(user_id=user.id,book_id=book_id).first(): raise HTTPException(409,"You have already reviewed this book")
    purchased=db.query(OrderItem).join(Order).filter(Order.user_id==user.id,OrderItem.book_id==book_id,Order.status=="completed").first() is not None
    row=Review(user_id=user.id,book_id=book_id,rating=payload.rating,title=payload.title,body=payload.body,status="pending",verified_purchase=purchased)
    db.add(row); db.commit(); db.refresh(row)
    return {"review":review_dict(row),"message":"Review submitted for moderation"}
@router.get("/reviews/moderation")
def moderation_reviews(status:str="pending",db:Session=Depends(get_db),user:User=MANAGERS):
    if status not in {"pending","approved","rejected"}: raise HTTPException(400,"Invalid status")
    rows=db.query(Review).options(selectinload(Review.book),selectinload(Review.user)).filter(Review.status==status).order_by(Review.created_at.asc()).all()
    return [{**review_dict(x),"book":{"id":x.book.id,"title":x.book.title}} for x in rows]
@router.get("/reviews/statistics")
def review_statistics(db:Session=Depends(get_db),user:User=MANAGERS):
    from sqlalchemy import func
    total=db.query(Review).count()
    pending=db.query(Review).filter(Review.status=="pending").count()
    approved=db.query(Review).filter(Review.status=="approved").count()
    rejected=db.query(Review).filter(Review.status=="rejected").count()
    avg=db.query(func.avg(Review.rating)).filter(Review.status=="approved").scalar()
    distribution=[]
    for score in range(5,0,-1):
        count=db.query(Review).filter(Review.status=="approved",Review.rating==score).count()
        distribution.append({"rating":score,"count":count})
    top=db.query(Review.book_id,func.count(Review.id),func.avg(Review.rating)).filter(Review.status=="approved").group_by(Review.book_id).order_by(func.count(Review.id).desc()).limit(10).all()
    top_books=[]
    for book_id,count,book_avg in top:
        book=db.query(Book).filter(Book.id==book_id).first()
        if book: top_books.append({"book_id":book_id,"title":book.title,"reviews_count":count,"average_rating":round(float(book_avg or 0),2)})
    verified=db.query(Review).filter(Review.status=="approved",Review.verified_purchase.is_(True)).count()
    return {"total":total,"pending":pending,"approved":approved,"rejected":rejected,
            "average_rating":round(float(avg),2) if avg is not None else None,
            "verified_purchase_count":verified,"distribution":distribution,"top_books":top_books}

@router.patch("/reviews/{review_id}/moderate")
def moderate_review(review_id:int,payload:ReviewModerate,db:Session=Depends(get_db),user:User=MANAGERS):
    row=db.query(Review).filter(Review.id==review_id).first()
    if not row: raise HTTPException(404,"Review not found")
    row.status=payload.status; db.commit(); db.refresh(row); row=db.query(Review).options(selectinload(Review.user)).filter_by(id=row.id).first(); return review_dict(row)

@router.post("/promotions/validate")
def validate_promotion(code:str,subtotal:Decimal=Query(gt=0),db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    promo=db.query(Promotion).filter(Promotion.code==code.strip().upper()).first()
    now=datetime.utcnow()
    if not promo or not promo.is_active: raise HTTPException(404,"Promotion code is invalid")
    if promo.starts_at and now<promo.starts_at: raise HTTPException(400,"Promotion has not started")
    if promo.ends_at and now>promo.ends_at: raise HTTPException(400,"Promotion has expired")
    if subtotal<promo.minimum_order: raise HTTPException(400,f"Minimum order is {promo.minimum_order}")
    if promo.max_uses is not None and promo.uses_count>=promo.max_uses: raise HTTPException(400,"Promotion usage limit reached")
    if promo.discount_type=="percent": amount=subtotal*Decimal(str(promo.discount_value))/Decimal(100)
    else: amount=min(subtotal,Decimal(str(promo.discount_value)))
    return {"valid":True,"code":promo.code,"discount_type":promo.discount_type,"discount_value":promo.discount_value,"discount_amount":amount,"total":subtotal-amount}
@router.get("/promotions")
def list_promotions(db:Session=Depends(get_db),user:User=MANAGERS): return db.query(Promotion).order_by(Promotion.created_at.desc()).all()
@router.post("/promotions",status_code=201)
def create_promotion(payload:PromotionCreate,db:Session=Depends(get_db),user:User=MANAGERS):
    data=payload.model_dump(); data["code"]=data["code"].strip().upper()
    if data["discount_type"]=="percent" and data["discount_value"]>100: raise HTTPException(400,"Percent discount cannot exceed 100")
    if data["ends_at"] and data["starts_at"] and data["ends_at"]<=data["starts_at"]: raise HTTPException(400,"End date must be after start date")
    if db.query(Promotion).filter_by(code=data["code"]).first(): raise HTTPException(409,"Code already exists")
    row=Promotion(**data); db.add(row); db.commit(); db.refresh(row); return row
@router.patch("/promotions/{promotion_id}/active")
def toggle_promotion(promotion_id:int,active:bool,db:Session=Depends(get_db),user:User=MANAGERS):
    row=db.query(Promotion).filter_by(id=promotion_id).first()
    if not row: raise HTTPException(404,"Promotion not found")
    row.is_active=active; db.commit(); return row

@router.get("/collections")
def public_collections(db:Session=Depends(get_db)):
    rows=db.query(Collection).filter(Collection.is_active.is_(True)).order_by(Collection.sort_order,Collection.title).all()
    return rows
@router.get("/collections/{slug}")
def collection_detail(slug:str,db:Session=Depends(get_db)):
    collection=db.query(Collection).filter(Collection.slug==slug,Collection.is_active.is_(True)).first()
    if not collection: raise HTTPException(404,"Collection not found")
    links=db.query(CollectionBook).filter_by(collection_id=collection.id).order_by(CollectionBook.sort_order).all()
    books=[db.query(Book).filter(Book.id==link.book_id,Book.is_active.is_(True)).first() for link in links]
    return {"collection":collection,"books":[b for b in books if b]}
@router.post("/collections",status_code=201)
def create_collection(payload:CollectionCreate,db:Session=Depends(get_db),user:User=MANAGERS):
    if db.query(Collection).filter_by(slug=payload.slug).first(): raise HTTPException(409,"Slug already exists")
    row=Collection(**payload.model_dump()); db.add(row); db.commit(); db.refresh(row); return row
@router.put("/collections/{collection_id}/books")
def set_collection_books(collection_id:int,payload:CollectionBooks,db:Session=Depends(get_db),user:User=MANAGERS):
    collection=db.query(Collection).filter_by(id=collection_id).first()
    if not collection: raise HTTPException(404,"Collection not found")
    ids=list(dict.fromkeys(payload.book_ids))
    books=db.query(Book).filter(Book.id.in_(ids),Book.is_active.is_(True)).all()
    if len(books)!=len(ids): raise HTTPException(400,"One or more books are missing or inactive")
    db.query(CollectionBook).filter_by(collection_id=collection_id).delete()
    for i,bid in enumerate(ids): db.add(CollectionBook(collection_id=collection_id,book_id=bid,sort_order=i))
    db.commit(); return {"collection_id":collection_id,"book_ids":ids}


@router.patch("/collections/{collection_id}")
def update_collection(collection_id:int,payload:CollectionUpdate,db:Session=Depends(get_db),user:User=MANAGERS):
    row=db.query(Collection).filter_by(id=collection_id).first()
    if not row: raise HTTPException(404,"Collection not found")
    data=payload.model_dump(exclude_unset=True)
    if "slug" in data and db.query(Collection).filter(Collection.slug==data["slug"],Collection.id!=collection_id).first():
        raise HTTPException(409,"Slug already exists")
    for k,v in data.items(): setattr(row,k,v)
    db.commit(); db.refresh(row); return row

@router.delete("/collections/{collection_id}")
def delete_collection(collection_id:int,db:Session=Depends(get_db),user:User=MANAGERS):
    row=db.query(Collection).filter_by(id=collection_id).first()
    if not row: raise HTTPException(404,"Collection not found")
    db.query(CollectionBook).filter_by(collection_id=collection_id).delete(synchronize_session=False)
    db.delete(row); db.commit(); return {"deleted":True,"id":collection_id}
