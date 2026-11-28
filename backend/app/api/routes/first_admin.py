from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.users import User, Role
from app.core.security import hash_password

router = APIRouter(prefix="/setup", tags=["initial setup"])

class FirstAdminRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=10, max_length=128)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)

@router.get("/first-admin/status")
def first_admin_status(db: Session = Depends(get_db)):
    admin_role = db.query(Role).filter(Role.name == "admin").first()
    exists = bool(admin_role and db.query(User).join(User.roles).filter(Role.name == "admin").count())
    return {"admin_exists": exists, "setup_required": not exists}

@router.post("/first-admin", status_code=201)
def create_first_admin(payload: FirstAdminRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=422, detail="Invalid email address")
    admin_role = db.query(Role).filter(Role.name == "admin").first()
    if admin_role and db.query(User).join(User.roles).filter(Role.name == "admin").count():
        raise HTTPException(status_code=409, detail="First administrator already exists")
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    if not admin_role:
        admin_role = Role(name="admin", description="Полный доступ к системе")
        db.add(admin_role); db.flush()
    user = User(email=email, password_hash=hash_password(payload.password),
                first_name=payload.first_name.strip(), last_name=payload.last_name.strip(),
                is_active=True, roles=[admin_role])
    db.add(user); db.commit()
    return {"created": True, "email": user.email, "message": "Первый администратор создан. Демонстрационные учётные записи не создавались."}
