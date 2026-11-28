from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, selectinload
from app.db.session import get_db
from app.models.users import User, Role
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserRead, ProfileUpdate, PasswordChangeRequest
from app.core.security import hash_password, verify_password, create_access_token
from app.core.config import settings
from app.api.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["authentication"])

def user_payload(user: User) -> UserRead:
    return UserRead(
        id=user.id, email=user.email, first_name=user.first_name, last_name=user.last_name,
        phone=user.phone, is_active=user.is_active, roles=[r.name for r in user.roles]
    )

def token_payload(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        expires_in=settings.access_token_expire_minutes * 60,
        user=user_payload(user),
    )

@router.post("/register", response_model=TokenResponse, status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    role = db.query(Role).filter(Role.name == "customer").first()
    if not role:
        raise HTTPException(status_code=503, detail="Role seed is not initialized")
    user = User(email=email, password_hash=hash_password(payload.password),
                first_name=payload.first_name.strip(), last_name=payload.last_name.strip(),
                roles=[role])
    db.add(user); db.commit(); db.refresh(user)
    db.query(User).options(selectinload(User.roles)).filter(User.id == user.id).first()
    user = db.query(User).options(selectinload(User.roles)).filter(User.id == user.id).first()
    return token_payload(user)

@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).options(selectinload(User.roles)).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")
    return token_payload(user)

@router.get("/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)):
    return user_payload(current_user)

@router.patch("/me", response_model=UserRead)
def update_profile(payload: ProfileUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    current_user.first_name = payload.first_name.strip()
    current_user.last_name = payload.last_name.strip()
    current_user.phone = payload.phone
    db.commit(); db.refresh(current_user)
    current_user = db.query(User).options(selectinload(User.roles)).filter(User.id == current_user.id).first()
    return user_payload(current_user)

@router.post("/change-password")
def change_password(payload: PasswordChangeRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"status": "ok", "message": "Password changed"}

@router.get("/demo-accounts")
def demo_accounts():
    if not settings.demo_mode:
        raise HTTPException(status_code=404, detail="Demo accounts are disabled")
    return {
        "accounts": [
            {"role": "admin", "email": settings.demo_admin_email, "password": settings.demo_admin_password},
            {"role": "manager", "email": settings.demo_manager_email, "password": settings.demo_manager_password},
            {"role": "customer", "email": settings.demo_customer_email, "password": settings.demo_customer_password},
            {"role": "courier", "email": settings.demo_courier_email, "password": settings.demo_courier_password},
        ],
        "notice": "Demo credentials are for local demonstration only. Change them before deployment."
    }


@router.post("/demo-login")
def demo_login(role: str = "customer", db: Session = Depends(get_db)):
    if not settings.demo_mode:
        raise HTTPException(status_code=404, detail="Demo access is disabled")
    if role not in {"customer", "admin"}:
        raise HTTPException(status_code=400, detail="Unsupported demo role")
    email = settings.demo_customer_email if role == "customer" else settings.demo_admin_email
    user = db.query(User).options(selectinload(User.roles)).filter(User.email == email.lower()).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=503, detail="Demo account is not initialized. Restart backend or run seed.py")
    token = create_access_token(str(user.id), expires_minutes=120, extra_claims={"demo_access": True, "demo_role": role})
    return {"access_token": token, "token_type": "bearer", "expires_in": 7200, "user": user_payload(user), "demo": True, "read_only": role == "admin"}
