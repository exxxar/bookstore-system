from pathlib import Path
from app.core.config import settings
from app.models.notifications import UserNotification, PushDevice

STATUS_TEXT = {
    "assigned": ("Курьер назначен", "К заказу назначен курьер."),
    "accepted": ("Курьер принял заказ", "Курьер подтвердил доставку вашего заказа."),
    "picked_up": ("Заказ забран", "Курьер забрал заказ и готовится к доставке."),
    "out_for_delivery": ("Заказ в пути", "Курьер направился к вам."),
    "delivered": ("Заказ доставлен", "Доставка завершена. Спасибо за покупку!"),
}

def notify_user(db, user_id:int, kind:str, title:str, message:str, assignment_id=None, dedupe_key=None, data=None):
    if dedupe_key and db.query(UserNotification).filter_by(user_id=user_id,dedupe_key=dedupe_key).first():
        return None
    row=UserNotification(user_id=user_id,assignment_id=assignment_id,kind=kind,title=title,message=message,dedupe_key=dedupe_key)
    db.add(row); db.flush()
    try_send_fcm(db,user_id,title,message,data or {})
    return row

def notify_assignment_customer(db, assignment, kind, dedupe_key=None):
    order=assignment.order
    if not order.user_id: return None
    title,message=STATUS_TEXT.get(kind,("Обновление доставки","Статус доставки изменён."))
    message=f"Заказ {order.order_number}: {message}"
    return notify_user(db,order.user_id,kind,title,message,assignment.id,dedupe_key or f"assignment:{assignment.id}:{kind}",{"order_id":order.id,"assignment_id":assignment.id,"kind":kind})

def try_send_fcm(db,user_id,title,message,data=None):
    """Best-effort Firebase delivery, disabled unless a service-account file is configured."""
    path=settings.firebase_service_account_path
    if not path or not Path(path).is_file(): return
    devices=db.query(PushDevice).filter_by(user_id=user_id,is_active=True).all()
    if not devices: return
    try:
        import firebase_admin
        from firebase_admin import credentials, messaging
        if not firebase_admin._apps:
            firebase_admin.initialize_app(credentials.Certificate(path))
        for device in devices:
            try:
                messaging.send(messaging.Message(notification=messaging.Notification(title=title,body=message),data={str(k):str(v) for k,v in (data or {}).items()},token=device.token))
            except Exception as exc:
                if "registration-token-not-registered" in str(exc).lower() or "invalid-registration-token" in str(exc).lower():
                    device.is_active=False
    except Exception:
        # Inbox notifications are retained even when push is unavailable.
        return
