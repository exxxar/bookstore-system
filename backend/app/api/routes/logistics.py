from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload
from app.db.session import get_db
from app.models import User, Order
from app.models.logistics import DeliveryAssignment, DeliveryEvent, CourierLocation
from app.api.deps import get_current_user, require_roles
from app.schemas.logistics import AssignCourierRequest, CourierStatusRequest, CourierLocationRequest, DispatchPlanRequest, DispatchPlanApplyRequest
from app.services.logistics import COURIER_TRANSITIONS, generate_delivery_code
from app.models.notifications import UserNotification, PushDevice
from app.services.notifications import notify_user, notify_assignment_customer
from app.core.config import settings
from pathlib import Path

router = APIRouter(tags=["logistics"])
DISPATCHERS = Depends(require_roles("admin", "manager"))
COURIERS = Depends(require_roles("courier"))

def _event(db, assignment, actor, event_type, note=None, latitude=None, longitude=None):
    db.add(DeliveryEvent(assignment_id=assignment.id, actor_id=actor.id, event_type=event_type,
        note=(note.strip() if note else None), latitude=latitude, longitude=longitude))

def _assignment_payload(a, include_code=False):
    o=a.order
    result={"assignment_id":a.id,"order_id":o.id,"order_number":o.order_number,"assignment_status":a.status,"route_sequence":a.route_sequence,"route_batch_id":a.route_batch_id,
        "assigned_at":a.assigned_at,"accepted_at":a.accepted_at,"picked_up_at":a.picked_up_at,
        "started_at":a.started_at,"delivered_at":a.delivered_at,"courier":{"id":a.courier.id,
        "name":f"{a.courier.first_name} {a.courier.last_name}".strip(),"email":a.courier.email,"phone":a.courier.phone},
        "customer_name":o.customer_name,"customer_phone":o.phone,"delivery_address":o.delivery_address,
        "delivery_method":o.delivery_method,"delivery_fee":float(o.delivery_fee or 0),"total":float(o.total or 0),
        "latitude":float(o.delivery_latitude) if o.delivery_latitude is not None else None,
        "longitude":float(o.delivery_longitude) if o.delivery_longitude is not None else None,
        "distance_km":float(o.delivery_distance_km) if o.delivery_distance_km is not None else None,
        "duration_minutes":o.delivery_duration_minutes,"route_geometry":o.delivery_route_geometry,
        "route_source":o.delivery_route_source,"items":[{"title":i.title_snapshot,"quantity":i.quantity} for i in o.items]}
    if include_code: result["delivery_confirmation_code"]=o.delivery_confirmation_code
    return result

@router.get("/admin/logistics/couriers")
def dispatcher_couriers(db: Session=Depends(get_db), _: User=DISPATCHERS):
    rows=db.query(User).options(selectinload(User.roles)).filter(User.is_active.is_(True)).all()
    return {"items":[{"id":u.id,"name":f"{u.first_name} {u.last_name}".strip(),"email":u.email,"phone":u.phone,
        "is_active":u.is_active,"roles":[r.name for r in u.roles]} for u in rows if "courier" in {r.name for r in u.roles}]}

@router.get("/admin/logistics/orders")
def dispatcher_orders(status: str|None=Query(default=None), assigned: bool|None=None,
                     page:int=Query(1,ge=1),page_size:int=Query(50,ge=1,le=200),
                     db:Session=Depends(get_db),_:User=DISPATCHERS):
    q=db.query(Order).options(selectinload(Order.items),selectinload(Order.user)).filter(Order.delivery_method=="courier",Order.status.notin_(["cancelled","completed"]))
    if status: q=q.filter(Order.status==status)
    if assigned is True: q=q.join(DeliveryAssignment)
    elif assigned is False: q=q.outerjoin(DeliveryAssignment).filter(DeliveryAssignment.id.is_(None))
    total=q.count(); rows=q.order_by(Order.created_at.asc()).offset((page-1)*page_size).limit(page_size).all()
    items=[]
    for o in rows:
        a=db.query(DeliveryAssignment).options(selectinload(DeliveryAssignment.courier)).filter_by(order_id=o.id).first()
        items.append({"order_id":o.id,"order_number":o.order_number,"order_status":o.status,"created_at":o.created_at,
            "customer_name":o.customer_name,"customer_phone":o.phone,"delivery_address":o.delivery_address,
            "delivery_fee":float(o.delivery_fee or 0),"total":float(o.total or 0),"distance_km":float(o.delivery_distance_km or 0),
            "courier":({"id":a.courier.id,"name":f"{a.courier.first_name} {a.courier.last_name}".strip(),"assignment_status":a.status} if a else None)})
    return {"items":items,"total":total,"page":page,"page_size":page_size}

@router.post("/admin/logistics/orders/{order_id}/assign",status_code=201)
def assign_courier(order_id:int,payload:AssignCourierRequest,db:Session=Depends(get_db),dispatcher:User=DISPATCHERS):
    order=db.query(Order).options(selectinload(Order.items)).filter(Order.id==order_id).first()
    if not order: raise HTTPException(404,"Заказ не найден")
    if order.delivery_method!="courier": raise HTTPException(409,"Заказ не предназначен для курьерской доставки")
    if order.status in {"cancelled","completed"}: raise HTTPException(409,"Заказ уже завершён или отменён")
    courier=db.query(User).options(selectinload(User.roles)).filter(User.id==payload.courier_id,User.is_active.is_(True)).first()
    if not courier or "courier" not in {r.name for r in courier.roles}: raise HTTPException(422,"Выбранный пользователь не является активным курьером")
    a=db.query(DeliveryAssignment).filter_by(order_id=order.id).first()
    if a:
        if a.status in {"picked_up","out_for_delivery","delivered"}: raise HTTPException(409,"Нельзя переназначить доставку после получения заказа курьером")
        a.courier_id=courier.id; a.assigned_by_id=dispatcher.id; a.status="assigned"; a.assigned_at=datetime.utcnow(); a.accepted_at=None; a.route_sequence=None; a.route_batch_id=None
    else:
        a=DeliveryAssignment(order_id=order.id,courier_id=courier.id,assigned_by_id=dispatcher.id,status="assigned")
        db.add(a); db.flush()
    if not order.delivery_confirmation_code: order.delivery_confirmation_code=generate_delivery_code()
    if order.status in {"new","confirmed"}: order.status="processing"
    _event(db,a,dispatcher,"assigned",payload.note)
    notify_assignment_customer(db,a,"assigned")
    notify_user(db,courier.id,"assigned","Новая доставка",f"Вам назначен заказ {order.order_number}.",a.id,f"assignment:{a.id}:courier-assigned",{"assignment_id":a.id,"order_id":order.id})
    db.commit(); db.refresh(a)
    return _assignment_payload(a)

@router.get("/courier/deliveries")
def my_deliveries(status:str|None=None,db:Session=Depends(get_db),courier:User=COURIERS):
    q=db.query(DeliveryAssignment).options(selectinload(DeliveryAssignment.order).selectinload(Order.items)).filter(DeliveryAssignment.courier_id==courier.id)
    if status: q=q.filter(DeliveryAssignment.status==status)
    rows=q.order_by(DeliveryAssignment.route_sequence.asc().nullslast(),DeliveryAssignment.assigned_at.asc()).all()
    return {"items":[_assignment_payload(a) for a in rows],"total":len(rows)}

@router.get("/courier/deliveries/{assignment_id}")
def courier_delivery_detail(assignment_id:int,db:Session=Depends(get_db),courier:User=COURIERS):
    a=db.query(DeliveryAssignment).options(selectinload(DeliveryAssignment.order).selectinload(Order.items)).filter_by(id=assignment_id,courier_id=courier.id).first()
    if not a: raise HTTPException(404,"Доставка не найдена")
    events=db.query(DeliveryEvent).options(selectinload(DeliveryEvent.actor)).filter_by(assignment_id=a.id).order_by(DeliveryEvent.created_at.asc()).all()
    return {**_assignment_payload(a),"events":[{"type":e.event_type,"note":e.note,"at":e.created_at,"actor":e.actor.first_name,"latitude":e.latitude,"longitude":e.longitude} for e in events]}

@router.patch("/courier/deliveries/{assignment_id}/status")
def courier_update_status(assignment_id:int,payload:CourierStatusRequest,db:Session=Depends(get_db),courier:User=COURIERS):
    a=db.query(DeliveryAssignment).options(selectinload(DeliveryAssignment.order).selectinload(Order.items)).filter_by(id=assignment_id,courier_id=courier.id).first()
    if not a: raise HTTPException(404,"Доставка не найдена")
    if payload.status not in COURIER_TRANSITIONS.get(a.status,set()): raise HTTPException(409,f"Недопустимый переход статуса: {a.status} → {payload.status}")
    now=datetime.utcnow(); o=a.order
    if payload.status=="accepted": a.accepted_at=now
    elif payload.status=="picked_up": a.picked_up_at=now; o.status="shipped"
    elif payload.status=="out_for_delivery": a.started_at=now; o.status="shipped"
    elif payload.status=="delivered":
        if not o.delivery_confirmation_code or payload.confirmation_code!=o.delivery_confirmation_code:
            raise HTTPException(422,"Неверный код подтверждения от получателя")
        a.delivered_at=now; o.status="completed"
    a.status=payload.status; a.updated_at=now
    _event(db,a,courier,payload.status,payload.note,payload.latitude,payload.longitude)
    notify_assignment_customer(db,a,payload.status)
    db.commit(); db.refresh(a)
    return _assignment_payload(a)

@router.get("/orders/{order_id}/delivery-events")
def customer_delivery_events(order_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    order=db.query(Order).filter_by(id=order_id,user_id=user.id).first()
    if not order: raise HTTPException(404,"Заказ не найден")
    a=db.query(DeliveryAssignment).filter_by(order_id=order_id).first()
    if not a: return {"items":[],"total":0}
    rows=db.query(DeliveryEvent).filter_by(assignment_id=a.id).order_by(DeliveryEvent.created_at.asc()).all()
    return {"items":[{"type":e.event_type,"note":e.note,"at":e.created_at} for e in rows],"total":len(rows)}


def _latest_location(db, assignment_id):
    return db.query(CourierLocation).filter_by(assignment_id=assignment_id).order_by(CourierLocation.recorded_at.desc()).first()

@router.post("/courier/deliveries/{assignment_id}/location", status_code=201)
def courier_update_location(assignment_id:int, payload:CourierLocationRequest, db:Session=Depends(get_db), courier:User=COURIERS):
    a=db.query(DeliveryAssignment).filter_by(id=assignment_id,courier_id=courier.id).first()
    if not a: raise HTTPException(404,"Доставка не найдена")
    if a.status not in {"accepted","picked_up","out_for_delivery"}: raise HTTPException(409,"Передача координат разрешена только для активной доставки")
    # Avoid noisy GPS history: retain snapshots no more frequently than every 20 seconds.
    previous=_latest_location(db,a.id); now=datetime.utcnow()
    # A long GPS gap is surfaced to dispatchers when the courier resumes reporting.
    if previous and (now-previous.recorded_at).total_seconds()>=600:
        from app.models.users import Role
        dispatcher_users=db.query(User).join(User.roles).filter(Role.name.in_("admin","manager"),User.is_active.is_(True)).all()
        gap_minutes=round((now-previous.recorded_at).total_seconds()/60)
        for dispatcher_user in dispatcher_users:
            notify_user(db,dispatcher_user.id,"gps_gap","Потеря GPS-сигнала",f"Курьер по заказу {a.order.order_number} не передавал координаты около {gap_minutes} минут.",a.id,f"assignment:{a.id}:gps-gap:{previous.recorded_at.isoformat()}",{"assignment_id":a.id,"order_id":a.order.id,"kind":"gps_gap"})
    if previous and (now-previous.recorded_at).total_seconds()<20:
        previous.latitude=payload.latitude; previous.longitude=payload.longitude; previous.accuracy_m=payload.accuracy_m; previous.heading=payload.heading; previous.speed_mps=payload.speed_mps; previous.recorded_at=now
        row=previous
    else:
        row=CourierLocation(assignment_id=a.id,courier_id=courier.id,latitude=payload.latitude,longitude=payload.longitude,accuracy_m=payload.accuracy_m,heading=payload.heading,speed_mps=payload.speed_mps,recorded_at=now); db.add(row)
    db.commit(); db.refresh(row)
    # Customer proximity notification: one notification per assignment, triggered at <=500 m.
    if a.order.delivery_latitude is not None and a.order.delivery_longitude is not None and a.status in {"picked_up","out_for_delivery"} and a.order.user_id:
        import math
        lat1,lon1,lat2,lon2=map(math.radians,[row.latitude,row.longitude,float(a.order.delivery_latitude),float(a.order.delivery_longitude)])
        dlat=lat2-lat1; dlon=lon2-lon1; h=math.sin(dlat/2)**2+math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
        distance=6371000*2*math.asin(min(1,math.sqrt(h)))
        if distance<=500:
            notify_user(db,a.order.user_id,"courier_near","Курьер рядом",f"Курьер по заказу {a.order.order_number} находится примерно в {round(distance)} м от вас.",a.id,f"assignment:{a.id}:nearby",{"assignment_id":a.id,"order_id":a.order.id,"kind":"courier_near"})
        # A rough proximity ETA notification; customer-facing ETA remains an estimate.
        estimated_speed_kmh=max(12.0,(row.speed_mps or 0)*3.6)
        eta_minutes=max(1,round((distance/1000)/estimated_speed_kmh*60))
        if eta_minutes<=10:
            notify_user(db,a.order.user_id,"eta_10","Курьер скоро прибудет",f"Ориентировочно курьер будет у вас через {eta_minutes} минут. Заказ {a.order.order_number}.",a.id,f"assignment:{a.id}:eta10",{"assignment_id":a.id,"order_id":a.order.id,"kind":"eta_10"})
        db.commit()
    return {"ok":True,"recorded_at":row.recorded_at,"latitude":row.latitude,"longitude":row.longitude}

@router.get("/admin/logistics/live")
def dispatcher_live_locations(db:Session=Depends(get_db), _:User=DISPATCHERS):
    active=db.query(DeliveryAssignment).options(selectinload(DeliveryAssignment.order),selectinload(DeliveryAssignment.courier)).filter(DeliveryAssignment.status.in_(["accepted","picked_up","out_for_delivery"])).all()
    items=[]
    for a in active:
        loc=_latest_location(db,a.id)
        if not loc: continue
        items.append({"assignment_id":a.id,"order_id":a.order_id,"order_number":a.order.order_number,"status":a.status,"courier_id":a.courier_id,"courier_name":f"{a.courier.first_name} {a.courier.last_name}".strip(),"latitude":loc.latitude,"longitude":loc.longitude,"accuracy_m":loc.accuracy_m,"heading":loc.heading,"speed_mps":loc.speed_mps,"recorded_at":loc.recorded_at,"destination_latitude":float(a.order.delivery_latitude) if a.order.delivery_latitude is not None else None,"destination_longitude":float(a.order.delivery_longitude) if a.order.delivery_longitude is not None else None,"address":a.order.delivery_address})
    return {"items":items,"total":len(items)}

@router.get("/orders/{order_id}/tracking")
def customer_live_tracking(order_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    order=db.query(Order).filter_by(id=order_id,user_id=user.id).first()
    if not order: raise HTTPException(404,"Заказ не найден")
    a=db.query(DeliveryAssignment).options(selectinload(DeliveryAssignment.courier)).filter_by(order_id=order_id).first()
    if not a: return {"tracking_available":False,"status":None,"location":None,"eta_minutes":None,"events":[]}
    loc=_latest_location(db,a.id)
    events=db.query(DeliveryEvent).filter_by(assignment_id=a.id).order_by(DeliveryEvent.created_at.desc()).limit(20).all()
    eta=None
    if loc and order.delivery_latitude is not None and order.delivery_longitude is not None:
        import math
        lat1,lon1,lat2,lon2=map(math.radians,[loc.latitude,loc.longitude,float(order.delivery_latitude),float(order.delivery_longitude)])
        dlat=lat2-lat1; dlon=lon2-lon1; h=math.sin(dlat/2)**2+math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
        distance=6371*2*math.asin(min(1,math.sqrt(h)))
        eta=max(1,round(distance/0.25*60)) if a.status in {"picked_up","out_for_delivery"} else None
    return {"tracking_available":bool(loc),"assignment_id":a.id,"status":a.status,"courier_name":f"{a.courier.first_name} {a.courier.last_name}".strip(),"location":({"latitude":loc.latitude,"longitude":loc.longitude,"accuracy_m":loc.accuracy_m,"heading":loc.heading,"speed_mps":loc.speed_mps,"recorded_at":loc.recorded_at} if loc else None),"destination":{"latitude":float(order.delivery_latitude) if order.delivery_latitude is not None else None,"longitude":float(order.delivery_longitude) if order.delivery_longitude is not None else None,"address":order.delivery_address},"eta_minutes":eta,"events":[{"type":e.event_type,"note":e.note,"at":e.created_at} for e in events]}


@router.get("/notifications")
def my_notifications(unread_only:bool=False,page:int=Query(1,ge=1),page_size:int=Query(30,ge=1,le=100),db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    q=db.query(UserNotification).filter_by(user_id=user.id)
    if unread_only: q=q.filter(UserNotification.read_at.is_(None))
    total=q.count(); rows=q.order_by(UserNotification.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()
    return {"items":[{"id":n.id,"kind":n.kind,"title":n.title,"message":n.message,"assignment_id":n.assignment_id,"read_at":n.read_at,"created_at":n.created_at} for n in rows],"total":total,"unread":db.query(UserNotification).filter_by(user_id=user.id,read_at=None).count(),"page":page,"page_size":page_size}

@router.patch("/notifications/{notification_id}/read")
def mark_notification_read(notification_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    row=db.query(UserNotification).filter_by(id=notification_id,user_id=user.id).first()
    if not row: raise HTTPException(404,"Уведомление не найдено")
    if row.read_at is None: row.read_at=datetime.utcnow(); db.commit()
    return {"ok":True,"read_at":row.read_at}

@router.post("/notifications/devices",status_code=201)
def register_push_device(payload:dict,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    token=str(payload.get("token","")).strip(); platform=str(payload.get("platform","android")).strip().lower()
    if len(token)<20 or len(token)>500: raise HTTPException(422,"Некорректный push-токен")
    if platform not in {"android","ios","web"}: raise HTTPException(422,"Неподдерживаемая платформа")
    device=db.query(PushDevice).filter_by(token=token).first()
    if device:
        device.user_id=user.id; device.platform=platform; device.is_active=True; device.updated_at=datetime.utcnow()
    else: db.add(PushDevice(user_id=user.id,token=token,platform=platform,is_active=True,updated_at=datetime.utcnow()))
    db.commit()
    return {"ok":True,"push_configured":bool(__import__("pathlib").Path(__import__("app.core.config",fromlist=["settings"]).settings.firebase_service_account_path).is_file() if __import__("app.core.config",fromlist=["settings"]).settings.firebase_service_account_path else False)}

@router.delete("/notifications/devices")
def unregister_push_device(payload:dict,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    token=str(payload.get("token","")).strip(); device=db.query(PushDevice).filter_by(token=token,user_id=user.id).first()
    if device: device.is_active=False; db.commit()
    return {"ok":True}

# Stage 6.6: heuristic auto-dispatch, route sequencing and operational analytics.
@router.post('/admin/logistics/orders/{order_id}/auto-assign', status_code=201)
def auto_assign_courier(order_id:int, db:Session=Depends(get_db), dispatcher:User=DISPATCHERS):
    from app.models.users import Role
    from app.services.delivery_optimization import haversine_km, assignment_score
    order=db.query(Order).filter_by(id=order_id).first()
    if not order: raise HTTPException(404,'Заказ не найден')
    if order.delivery_method!='courier' or order.status in {'cancelled','completed'}: raise HTTPException(409,'Заказ не доступен для назначения')
    existing=db.query(DeliveryAssignment).filter_by(order_id=order.id).first()
    if existing and existing.status in {'picked_up','out_for_delivery','delivered'}: raise HTTPException(409,'Заказ уже получен курьером')
    couriers=db.query(User).options(selectinload(User.roles)).filter(User.is_active.is_(True)).all()
    couriers=[u for u in couriers if 'courier' in {r.name for r in u.roles}]
    if not couriers: raise HTTPException(409,'Нет активных курьеров')
    scored=[]
    for c in couriers:
        active=db.query(DeliveryAssignment).filter(DeliveryAssignment.courier_id==c.id,DeliveryAssignment.status.in_(['assigned','accepted','picked_up','out_for_delivery'])).count()
        latest=db.query(CourierLocation).filter_by(courier_id=c.id).order_by(CourierLocation.recorded_at.desc()).first()
        dist=haversine_km(latest.latitude,latest.longitude,float(order.delivery_latitude),float(order.delivery_longitude)) if latest and order.delivery_latitude is not None and order.delivery_longitude is not None else None
        total=db.query(DeliveryAssignment).filter(DeliveryAssignment.courier_id==c.id,DeliveryAssignment.status=='delivered').count()
        recent=db.query(DeliveryAssignment).filter(DeliveryAssignment.courier_id==c.id,DeliveryAssignment.status.in_(['cancelled','delivered'])).count()
        reliability=(total/max(1,recent)) if recent else 0.9
        score=assignment_score(dist,active,reliability)
        scored.append((score,c,dist,active,latest))
    scored.sort(key=lambda x:x[0]); _,courier,dist,load,latest=scored[0]
    if existing:
        existing.courier_id=courier.id;existing.assigned_by_id=dispatcher.id;existing.status='assigned';existing.assigned_at=datetime.utcnow();existing.accepted_at=None;existing.route_sequence=None;existing.route_batch_id=None
        a=existing
    else:
        a=DeliveryAssignment(order_id=order.id,courier_id=courier.id,assigned_by_id=dispatcher.id,status='assigned');db.add(a);db.flush()
    if not order.delivery_confirmation_code: order.delivery_confirmation_code=generate_delivery_code()
    if order.status in {'new','confirmed'}: order.status='processing'
    _event(db,a,dispatcher,'auto_assigned',f'Автоматический выбор: расстояние {dist:.2f} км' if dist is not None else 'Автоматический выбор по нагрузке; GPS недоступен')
    notify_assignment_customer(db,a,'assigned')
    notify_user(db,courier.id,'assigned','Новая доставка',f'Вам автоматически назначен заказ {order.order_number}.',a.id,f'assignment:{a.id}:courier-assigned',{'assignment_id':a.id,'order_id':order.id})
    db.commit();db.refresh(a)
    result=_assignment_payload(a);result['optimization']={'distance_to_destination_km':round(dist,2) if dist is not None else None,'active_load':load,'score':round(scored[0][0],3),'gps_available':bool(latest)}
    return result

@router.get('/admin/logistics/analytics')
def logistics_analytics(days:int=Query(30,ge=1,le=365),db:Session=Depends(get_db),_:User=DISPATCHERS):
    from datetime import timedelta
    from app.services.delivery_optimization import haversine_km
    since=datetime.utcnow()-timedelta(days=days)
    assignments=db.query(DeliveryAssignment).filter(DeliveryAssignment.assigned_at>=since).all()
    delivered=[a for a in assignments if a.status=='delivered' and a.delivered_at]
    durations=[max(0,(a.delivered_at-(a.started_at or a.picked_up_at or a.assigned_at)).total_seconds()/60) for a in delivered]
    active=[a for a in assignments if a.status in {'assigned','accepted','picked_up','out_for_delivery'}]
    delays=[]
    now=datetime.utcnow()
    for a in active:
        if a.status=='out_for_delivery' and a.started_at and a.order.delivery_duration_minutes:
            elapsed=(now-a.started_at).total_seconds()/60
            estimate=float(a.order.delivery_duration_minutes)
            if elapsed>estimate*1.25:
                delays.append({'assignment_id':a.id,'order_id':a.order_id,'order_number':a.order.order_number,'courier_id':a.courier_id,'courier_name':f'{a.courier.first_name} {a.courier.last_name}'.strip(),'elapsed_minutes':round(elapsed),'estimated_minutes':round(estimate),'delay_minutes':round(elapsed-estimate)})
    courier_ids={a.courier_id for a in assignments}|{a.courier_id for a in active}
    courier_stats=[]
    for cid in courier_ids:
        user=db.query(User).filter_by(id=cid).first()
        rows=[a for a in assignments if a.courier_id==cid]
        done=[a for a in rows if a.status=='delivered' and a.delivered_at]
        times=[max(0,(a.delivered_at-(a.started_at or a.picked_up_at or a.assigned_at)).total_seconds()/60) for a in done]
        courier_stats.append({'courier_id':cid,'name':f'{user.first_name} {user.last_name}'.strip() if user else '—','assigned':len(rows),'delivered':len(done),'active':sum(a.status in {'assigned','accepted','picked_up','out_for_delivery'} for a in rows),'avg_delivery_minutes':round(sum(times)/len(times),1) if times else None,'completion_rate':round(len(done)/len(rows)*100,1) if rows else 0})
    heat=[]
    for a in delivered:
        if a.order.delivery_latitude is None or a.order.delivery_longitude is None:continue
        lat=float(a.order.delivery_latitude);lon=float(a.order.delivery_longitude)
        key=(round(lat,2),round(lon,2)); heat.append(key)
    from collections import Counter
    zones=Counter(heat)
    return {'period_days':days,'summary':{'assignments':len(assignments),'delivered':len(delivered),'active':len(active),'avg_delivery_minutes':round(sum(durations)/len(durations),1) if durations else None,'delayed':len(delays),'completion_rate':round(len(delivered)/len(assignments)*100,1) if assignments else 0},'couriers':sorted(courier_stats,key=lambda x:(-x['delivered'],x['avg_delivery_minutes'] or 9999)),'delays':delays,'heatmap':[{'latitude':lat,'longitude':lon,'count':count} for (lat,lon),count in zones.most_common(30)]}

@router.post('/admin/logistics/dispatch-plan/apply')
def apply_visual_dispatch_plan(payload:DispatchPlanApplyRequest, db:Session=Depends(get_db), dispatcher:User=DISPATCHERS):
    import uuid
    pairs=[(x.order_id,x.courier_id,x.route_sequence) for x in payload.assignments]
    order_ids=[x[0] for x in pairs]
    if len(order_ids)!=len(set(order_ids)): raise HTTPException(422,'В плане повторяются заказы')
    sequences_by_courier={}
    for _,cid,sequence in pairs:
        sequences_by_courier.setdefault(cid,set()).add(sequence)
    if any(len(sequences_by_courier[cid])!=sum(1 for _,c,_ in pairs if c==cid) for cid in sequences_by_courier): raise HTTPException(422,'У курьера повторяются номера остановок')
    couriers_ids=list(dict.fromkeys(x[1] for x in pairs))
    orders=db.query(Order).options(selectinload(Order.items)).filter(Order.id.in_(order_ids),Order.delivery_method=='courier',Order.status.notin_(['cancelled','completed'])).all()
    if len(orders)!=len(order_ids): raise HTTPException(404,'Один или несколько заказов недоступны для доставки')
    couriers=db.query(User).options(selectinload(User.roles)).filter(User.id.in_(couriers_ids),User.is_active.is_(True)).all()
    valid={u.id:u for u in couriers if 'courier' in {r.name for r in u.roles}}
    if len(valid)!=len(couriers_ids): raise HTTPException(422,'В плане присутствует неактивный пользователь или пользователь без роли courier')
    for o in orders:
        existing=db.query(DeliveryAssignment).filter_by(order_id=o.id).first()
        if existing and existing.status in {'picked_up','out_for_delivery','delivered'}: raise HTTPException(409,f'Заказ {o.order_number} уже у курьера и не может быть переназначен')
    batch_id=str(uuid.uuid4()); applied=[]
    for oid,cid,sequence in pairs:
        o=next(x for x in orders if x.id==oid);a=db.query(DeliveryAssignment).filter_by(order_id=oid).first()
        if a:
            a.courier_id=cid;a.assigned_by_id=dispatcher.id;a.status='assigned';a.assigned_at=datetime.utcnow();a.accepted_at=None;a.route_sequence=sequence;a.route_batch_id=batch_id
        else:
            a=DeliveryAssignment(order_id=oid,courier_id=cid,assigned_by_id=dispatcher.id,status='assigned',route_sequence=sequence,route_batch_id=batch_id);db.add(a);db.flush()
        if not o.delivery_confirmation_code:o.delivery_confirmation_code=generate_delivery_code()
        if o.status in {'new','confirmed'}:o.status='processing'
        _event(db,a,dispatcher,'visual_dispatch_assigned',f'Визуальный маршрут Stage 6.8; курьер {cid}, остановка {sequence}')
        notify_assignment_customer(db,a,'assigned')
        notify_user(db,cid,'assigned','Новая доставка',f'Вам назначен заказ {o.order_number} по визуальному маршруту.',a.id,f'assignment:{a.id}:visual-dispatch:{batch_id}',{'assignment_id':a.id,'order_id':o.id,'route_sequence':sequence})
        applied.append({'order_id':oid,'courier_id':cid,'assignment_id':a.id,'route_sequence':sequence})
    db.commit()
    return {'ok':True,'route_batch_id':batch_id,'applied':applied,'total':len(applied)}

@router.post('/admin/logistics/route-plan')
def logistics_route_plan(payload:dict,db:Session=Depends(get_db),_:User=DISPATCHERS):
    from app.services.delivery_optimization import greedy_route, haversine_km
    ids=payload.get('order_ids') or []
    if not isinstance(ids,list) or not ids or len(ids)>30: raise HTTPException(422,'Передайте от 1 до 30 заказов')
    orders=db.query(Order).filter(Order.id.in_([int(x) for x in ids]),Order.delivery_method=='courier',Order.status.notin_(['cancelled','completed'])).all()
    points=[{'order_id':o.id,'order_number':o.order_number,'address':o.delivery_address,'latitude':float(o.delivery_latitude) if o.delivery_latitude is not None else None,'longitude':float(o.delivery_longitude) if o.delivery_longitude is not None else None,'delivery_duration_minutes':o.delivery_duration_minutes} for o in orders]
    if len(points)!=len(set(map(int,ids))): raise HTTPException(404,'Один или несколько заказов не найдены или не доступны для доставки')
    start_lat=payload.get('start_latitude');start_lon=payload.get('start_longitude')
    if start_lat is None or start_lon is None:
        from app.services.delivery import get_delivery_settings
        depot=get_delivery_settings(db)
        start_lat=depot.get('origin_latitude');start_lon=depot.get('origin_longitude')
    order=greedy_route(points,start_lat,start_lon)
    sequenced=[];total_km=0;lat,lon=start_lat,start_lon
    for seq,idx in enumerate(order,1):
        p=points[idx];distance=haversine_km(lat,lon,p['latitude'],p['longitude']) if lat is not None and lon is not None and p['latitude'] is not None and p['longitude'] is not None else None
        if distance is not None:total_km+=distance
        sequenced.append({**p,'sequence':seq,'leg_distance_km':round(distance,2) if distance is not None else None})
        lat,lon=p['latitude'],p['longitude']
    return {'algorithm':'greedy_nearest_next','stops':sequenced,'estimated_total_distance_km':round(total_km,2) if total_km else None,'start_point':({'latitude':start_lat,'longitude':start_lon} if start_lat is not None and start_lon is not None else None),'note':'Оптимизация по прямому расстоянию; последовательность дорожных остановок следует уточнять OSRM/Valhalla.'}

# Stage 6.7: multi-courier dispatch with road matrix (OSRM) and fallback matrix.
@router.post('/admin/logistics/dispatch-plan')
def multi_courier_dispatch_plan(payload:DispatchPlanRequest, db:Session=Depends(get_db), dispatcher:User=DISPATCHERS):
    from app.services.route_optimizer import build_fallback_matrix, fetch_osrm_matrix, plan_multi_courier
    from app.services.delivery_optimization import haversine_km
    from app.core.config import settings
    ids=list(dict.fromkeys(payload.order_ids)); courier_ids=list(dict.fromkeys(payload.courier_ids))
    orders=db.query(Order).filter(Order.id.in_(ids),Order.delivery_method=='courier',Order.status.notin_(['cancelled','completed'])).all()
    if len(orders)!=len(ids): raise HTTPException(404,'Некоторые заказы недоступны для доставки')
    order_by_id={o.id:o for o in orders}
    for o in orders:
        if o.delivery_latitude is None or o.delivery_longitude is None:
            raise HTTPException(422,f'У заказа {o.order_number} отсутствуют координаты доставки')
        a=db.query(DeliveryAssignment).filter_by(order_id=o.id).first()
        if a and a.status in {'picked_up','out_for_delivery','delivered'}:
            raise HTTPException(409,f'Заказ {o.order_number} уже находится у курьера и не может быть включён в план')
    couriers=db.query(User).options(selectinload(User.roles)).filter(User.id.in_(courier_ids),User.is_active.is_(True)).all()
    valid={u.id:u for u in couriers if 'courier' in {r.name for r in u.roles}}
    if len(valid)!=len(courier_ids): raise HTTPException(422,'Список содержит неактивного пользователя или пользователя без роли courier')
    depot=None
    from app.services.delivery import get_delivery_settings
    delivery_cfg=get_delivery_settings(db)
    if delivery_cfg.get('origin_latitude') is not None and delivery_cfg.get('origin_longitude') is not None:
        depot={'latitude':float(delivery_cfg['origin_latitude']),'longitude':float(delivery_cfg['origin_longitude']),'label':'Склад / магазин'}
    else:
        # Stable fallback: use first order coordinate as the origin, clearly flagged.
        depot={'latitude':float(orders[0].delivery_latitude),'longitude':float(orders[0].delivery_longitude),'label':'Первая точка (резервный старт)'}
    points=[depot]; start_indices={}; initial_loads={}; gps_start_info={}
    from datetime import timedelta
    cutoff=datetime.utcnow()-timedelta(minutes=10)
    for cid in courier_ids:
        active_count=db.query(DeliveryAssignment).filter(DeliveryAssignment.courier_id==cid,DeliveryAssignment.status.in_(['assigned','accepted','picked_up','out_for_delivery'])).count()
        initial_loads[cid]=active_count
        latest=db.query(CourierLocation).filter_by(courier_id=cid).order_by(CourierLocation.recorded_at.desc()).first()
        if latest and latest.recorded_at and latest.recorded_at>=cutoff:
            points.append({'latitude':float(latest.latitude),'longitude':float(latest.longitude),'label':f'GPS курьера {cid}'})
            start_indices[cid]=len(points)-1
            gps_start_info[cid]={'source':'live_gps','recorded_at':latest.recorded_at}
        else:
            start_indices[cid]=0
            gps_start_info[cid]={'source':'depot','recorded_at':latest.recorded_at if latest else None}
    points += [{'order_id':o.id,'order_number':o.order_number,'address':o.delivery_address,'latitude':float(o.delivery_latitude),'longitude':float(o.delivery_longitude),'delivery_duration_minutes':o.delivery_duration_minutes} for o in orders]
    source='osrm'; matrix=None; matrix_error=None
    try:
        matrix=fetch_osrm_matrix(points,settings.osrm_base_url,settings.osrm_timeout_seconds)
    except Exception as exc:
        matrix_error=str(exc)[:180]; source='geographic_fallback'
        matrix=build_fallback_matrix(points,road_factor=float(delivery_cfg.get('road_factor') or 1.25),average_speed_kmh=25)
    routes,missing=plan_multi_courier(points,courier_ids,matrix,max_stops=payload.max_stops_per_courier,initial_loads=initial_loads,start_indices=start_indices)
    for route in routes:
        route['start_source']=gps_start_info[route['courier_id']]['source']; route['start_recorded_at']=gps_start_info[route['courier_id']]['recorded_at']; route['start_location']={'latitude':points[start_indices[route['courier_id']]]['latitude'],'longitude':points[start_indices[route['courier_id']]]['longitude']}
    for route in routes:
        c=valid[route['courier_id']]; route['courier']={'id':c.id,'name':f'{c.first_name} {c.last_name}'.strip()}
    applied=[]
    batch_id=None
    if payload.apply_assignments:
        import uuid
        batch_id=str(uuid.uuid4())
        route_for={s['order_id']:(r['courier_id'],s['sequence']) for r in routes for s in r['stops']}
        for oid,(cid,sequence) in route_for.items():
            o=order_by_id[oid]; a=db.query(DeliveryAssignment).filter_by(order_id=o.id).first()
            if a:
                a.courier_id=cid;a.assigned_by_id=dispatcher.id;a.status='assigned';a.assigned_at=datetime.utcnow();a.accepted_at=None;a.route_sequence=sequence;a.route_batch_id=batch_id
            else:
                a=DeliveryAssignment(order_id=o.id,courier_id=cid,assigned_by_id=dispatcher.id,status='assigned',route_sequence=sequence,route_batch_id=batch_id);db.add(a);db.flush()
            if not o.delivery_confirmation_code:o.delivery_confirmation_code=generate_delivery_code()
            if o.status in {'new','confirmed'}:o.status='processing'
            _event(db,a,dispatcher,'dispatch_plan_assigned',f'Назначено в групповом плане Stage 6.8; курьер {cid}, остановка {sequence}')
            notify_assignment_customer(db,a,'assigned')
            notify_user(db,cid,'assigned','Новая доставка',f'Вам назначен заказ {o.order_number} по маршрутному плану.',a.id,f'assignment:{a.id}:dispatch-plan',{'assignment_id':a.id,'order_id':o.id})
            applied.append({'order_id':oid,'courier_id':cid,'assignment_id':a.id})
        db.commit()
    return {'algorithm':'cheapest_insertion_multi_courier','matrix_source':source,'matrix_error':matrix_error,'max_stops_per_courier':payload.max_stops_per_courier,'depot':depot,'routes':routes,'unassigned_order_ids':missing,'total_distance_km':round(sum(r['estimated_distance_km'] for r in routes),2),'total_duration_minutes':round(sum(r['estimated_duration_minutes'] for r in routes),1),'assignments_applied':bool(payload.apply_assignments),'route_batch_id':batch_id,'applied':applied,'note':'OSRM использует дорожную матрицу; при недоступности сервиса расчёт выполняется по расстоянию по прямой с коэффициентом 1.25 и скоростью 25 км/ч. План не назначает заказы автоматически, пока apply_assignments=false.'}
