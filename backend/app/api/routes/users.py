from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload
from app.db.session import get_db
from app.models.users import User, Role
from app.api.deps import require_roles
from app.schemas.auth import UserRead
from app.api.routes.auth import user_payload

router = APIRouter(prefix="/users", tags=["users"])

@router.get("", response_model=list[UserRead])
def list_users(
    q: str | None = None,
    role: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "manager")),
):
    query = db.query(User).options(selectinload(User.roles))
    if q:
        term = f"%{q.strip()}%"
        query = query.filter(User.email.ilike(term) | User.first_name.ilike(term) | User.last_name.ilike(term))
    if role:
        query = query.join(User.roles).filter(Role.name == role)
    return [user_payload(u) for u in query.order_by(User.id.desc()).offset(offset).limit(limit).all()]

@router.patch("/{user_id}/status")
def set_user_status(
    user_id: int,
    active: bool,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    if user_id == admin.id and not active:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own account")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = active
    db.commit()
    return {"id": user.id, "is_active": user.is_active}

@router.put("/{user_id}/roles")
def assign_roles(
    user_id: int,
    role_names: list[str],
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
):
    user = db.query(User).options(selectinload(User.roles)).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    roles = db.query(Role).filter(Role.name.in_(role_names)).all()
    found = {r.name for r in roles}
    if found != set(role_names):
        raise HTTPException(status_code=400, detail="One or more roles do not exist")
    user.roles = roles
    db.commit()
    return {"user_id": user.id, "roles": role_names}
