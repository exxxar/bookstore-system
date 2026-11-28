from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session, selectinload
import jwt
from app.db.session import get_db
from app.models.users import User
from app.core.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials:
        raise HTTPException(status_code=401, detail="Authentication required")
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload.get("sub", ""))
    except (jwt.PyJWTError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.query(User).options(selectinload(User.roles)).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User is inactive or not found")
    return user

def require_roles(*allowed_roles: str):
    def checker(request: Request, user: User = Depends(get_current_user)):
        credentials = request.headers.get("authorization", "")
        demo_mode = False
        if credentials.lower().startswith("bearer "):
            try:
                demo_mode = bool(decode_access_token(credentials[7:]).get("demo_access"))
            except Exception:
                demo_mode = False
        if demo_mode and request.method not in {"GET", "HEAD", "OPTIONS"}:
            raise HTTPException(status_code=403, detail="Демо-доступ доступен только для просмотра")
        role_names = {role.name for role in user.roles}
        if not role_names.intersection(allowed_roles):
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return checker


def get_optional_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme), db: Session = Depends(get_db)) -> User | None:
    if not credentials:
        return None
    try:
        payload=decode_access_token(credentials.credentials)
        user_id=int(payload.get("sub", ""))
    except (jwt.PyJWTError,ValueError,TypeError):
        return None
    user=db.query(User).options(selectinload(User.roles)).filter(User.id==user_id).first()
    return user if user and user.is_active else None
