import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import User, StoreSetting
from app.api.deps import require_roles, get_current_user
from app.schemas.delivery import DeliveryQuoteRequest, DeliverySettingsUpdate
from app.services.delivery import get_delivery_settings, calculate_delivery_quote

router = APIRouter(tags=["delivery"])
MANAGERS = Depends(require_roles("admin", "manager"))

@router.get("/orders/delivery/settings")
def public_delivery_settings(db: Session = Depends(get_db)):
    settings = get_delivery_settings(db)
    return {"enabled": settings["enabled"], "origin_latitude": settings["origin_latitude"], "origin_longitude": settings["origin_longitude"], "max_radius_km": settings["max_radius_km"], "free_delivery_over": settings["free_delivery_over"], "configured": settings["origin_latitude"] is not None and settings["origin_longitude"] is not None, "zones": settings["zones"]}

@router.post("/orders/delivery/quote")
def quote_delivery(payload: DeliveryQuoteRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    settings = get_delivery_settings(db)
    quote = calculate_delivery_quote(settings, payload.latitude, payload.longitude, payload.subtotal)
    if not quote.get("available"):
        raise HTTPException(422, detail=quote.get("message") or "Доставка недоступна")
    return {**quote, "currency": "RUB", "origin": {"latitude": settings["origin_latitude"], "longitude": settings["origin_longitude"]}, "destination": {"latitude": payload.latitude, "longitude": payload.longitude}, "tariff": {"base_fee": settings["base_fee"], "per_km_fee": settings["per_km_fee"], "minimum_fee": settings["minimum_fee"], "road_factor": settings["road_factor"]}}

@router.get("/admin/delivery/settings")
def admin_get_delivery_settings(db: Session = Depends(get_db), _: User = MANAGERS):
    return get_delivery_settings(db)

@router.put("/admin/delivery/settings")
def admin_save_delivery_settings(payload: DeliverySettingsUpdate, db: Session = Depends(get_db), admin: User = MANAGERS):
    values = payload.model_dump()
    for key, value in values.items():
        setting_key = "delivery_" + key
        stored = json.dumps(value, ensure_ascii=False) if key == "zones" else ("" if value is None else str(value))
        row = db.query(StoreSetting).filter(StoreSetting.key == setting_key).first()
        if row: row.value = stored
        else: db.add(StoreSetting(key=setting_key, value=stored))
    db.commit()
    return get_delivery_settings(db)

# Saved customer addresses and pickup locations.
from datetime import datetime
from app.models.delivery import SavedAddress, PickupPoint
from app.schemas.delivery import SavedAddressCreate, PickupPointCreate

@router.get("/orders/delivery/addresses")
def list_saved_addresses(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(SavedAddress).filter(SavedAddress.user_id == user.id).order_by(SavedAddress.updated_at.desc()).all()
    return {"items": rows, "total": len(rows)}

@router.post("/orders/delivery/addresses", status_code=201)
def create_saved_address(payload: SavedAddressCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = SavedAddress(user_id=user.id, label=payload.label.strip(), address=payload.address.strip(), latitude=payload.latitude, longitude=payload.longitude, comment=payload.comment.strip() if payload.comment else None)
    db.add(row); db.commit(); db.refresh(row)
    return row

@router.put("/orders/delivery/addresses/{address_id}")
def update_saved_address(address_id: int, payload: SavedAddressCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = db.query(SavedAddress).filter(SavedAddress.id == address_id, SavedAddress.user_id == user.id).first()
    if not row: raise HTTPException(404, "Address not found")
    for key, value in payload.model_dump().items(): setattr(row, key, value.strip() if isinstance(value, str) else value)
    row.updated_at = datetime.utcnow(); db.commit(); db.refresh(row)
    return row

@router.delete("/orders/delivery/addresses/{address_id}")
def delete_saved_address(address_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = db.query(SavedAddress).filter(SavedAddress.id == address_id, SavedAddress.user_id == user.id).first()
    if not row: raise HTTPException(404, "Address not found")
    db.delete(row); db.commit(); return {"deleted": True}

@router.get("/orders/delivery/pickup-points")
def list_pickup_points(db: Session = Depends(get_db)):
    rows = db.query(PickupPoint).filter(PickupPoint.is_active.is_(True)).order_by(PickupPoint.name.asc()).all()
    return {"items": rows, "total": len(rows)}

@router.get("/admin/delivery/pickup-points")
def admin_list_pickup_points(db: Session = Depends(get_db), _: User = MANAGERS):
    rows = db.query(PickupPoint).order_by(PickupPoint.name.asc()).all()
    return {"items": rows, "total": len(rows)}

@router.post("/admin/delivery/pickup-points", status_code=201)
def admin_create_pickup_point(payload: PickupPointCreate, db: Session = Depends(get_db), _: User = MANAGERS):
    row = PickupPoint(**payload.model_dump()); db.add(row); db.commit(); db.refresh(row); return row

@router.put("/admin/delivery/pickup-points/{point_id}")
def admin_update_pickup_point(point_id: int, payload: PickupPointCreate, db: Session = Depends(get_db), _: User = MANAGERS):
    row = db.query(PickupPoint).filter(PickupPoint.id == point_id).first()
    if not row: raise HTTPException(404, "Pickup point not found")
    for key, value in payload.model_dump().items(): setattr(row, key, value)
    row.updated_at = datetime.utcnow(); db.commit(); db.refresh(row); return row

@router.delete("/admin/delivery/pickup-points/{point_id}")
def admin_delete_pickup_point(point_id: int, db: Session = Depends(get_db), _: User = MANAGERS):
    row = db.query(PickupPoint).filter(PickupPoint.id == point_id).first()
    if not row: raise HTTPException(404, "Pickup point not found")
    db.delete(row); db.commit(); return {"deleted": True}
