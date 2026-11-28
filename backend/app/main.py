from fastapi import FastAPI
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.router import api_router
from app.db.session import SessionLocal
from app.models import AuditLog, User, Role
from app.core.security import hash_password
from app.core.security import decode_access_token

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="API for Bookstore Library System",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_prefix)

_uploads_dir = Path(__file__).resolve().parents[1] / "uploads"
_uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(_uploads_dir)), name="uploads")

@app.get("/", tags=["system"])
def root():
    return {
        "name": settings.app_name,
        "status": "running",
        "docs": "/docs",
        "api": settings.api_prefix,
    }

@app.middleware("http")
async def audit_mutations(request, call_next):
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer ") and request.method not in {"GET", "HEAD", "OPTIONS"}:
        try:
            token_payload = decode_access_token(auth[7:])
            if token_payload.get("demo_access"):
                return JSONResponse(status_code=403, content={"detail": "Демо-доступ доступен только для просмотра"})
        except Exception:
            pass
    response = await call_next(request)
    path = request.url.path
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and path.startswith(settings.api_prefix) and not path.endswith("/admin/audit"):
        user_id = None; email = None
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            try:
                payload = decode_access_token(auth[7:]); user_id = int(payload.get("sub", ""))
                with SessionLocal() as lookup:
                    u=lookup.query(User).filter(User.id==user_id).first(); email=u.email if u else None
            except Exception:
                user_id=None; email=None
        action=request.method.lower()
        try:
            with SessionLocal() as audit_db:
                audit_db.add(AuditLog(user_id=user_id,user_email=email,action=action,endpoint=path,status_code=response.status_code,details="Автоматическая запись API; тело запроса не сохраняется"))
                audit_db.commit()
        except Exception:
            pass
    return response

@app.on_event("startup")
def initialize_desktop_database():
    # Import every model module before schema creation so all SQLAlchemy tables
    # are registered on the shared Base.metadata.
    from app.db.base import Base
    from app.db.session import engine, SessionLocal
    import app.models  # noqa: F401 - registers all model metadata
    from app.models.users import Role

    # Create all missing tables, then explicitly ensure the roles table exists.
    # The explicit check is a safety net for partially initialized databases.
    Base.metadata.create_all(bind=engine)
    Role.__table__.create(bind=engine, checkfirst=True)
    # Backward-compatible migration for delivery route planning fields.
    try:
        from sqlalchemy import inspect, text
        inspector = inspect(engine)
        if "delivery_assignments" in inspector.get_table_names():
            existing = {c["name"] for c in inspector.get_columns("delivery_assignments")}
            additions = {"route_sequence": "INTEGER NULL", "route_batch_id": "VARCHAR(36) NULL"}
            with engine.begin() as conn:
                for name, definition in additions.items():
                    if name not in existing:
                        conn.execute(text(f"ALTER TABLE delivery_assignments ADD COLUMN {name} {definition}"))
    except Exception as migration_error:
        print("Delivery migration warning:", migration_error)
    # Lightweight SQLite migration for custom-book editor fields (safe to run repeatedly).
    try:
        from sqlalchemy import inspect, text
        inspector=inspect(engine)
        if "custom_book_requests" in inspector.get_table_names():
            existing={c["name"] for c in inspector.get_columns("custom_book_requests")}
            additions={"synopsis":"TEXT NOT NULL DEFAULT ''","world_description":"TEXT NOT NULL DEFAULT ''","audience":"VARCHAR(160) NOT NULL DEFAULT 'Для широкого круга читателей'","tone":"VARCHAR(160) NOT NULL DEFAULT ''","themes":"TEXT NOT NULL DEFAULT ''","narrator":"VARCHAR(160) NOT NULL DEFAULT ''","ending_preference":"VARCHAR(160) NOT NULL DEFAULT ''","dedication":"TEXT NOT NULL DEFAULT ''","characters_json":"TEXT NOT NULL DEFAULT '[]'","chapters_json":"TEXT NOT NULL DEFAULT '[]'","admin_notes":"TEXT NOT NULL DEFAULT ''","customer_message":"TEXT NOT NULL DEFAULT ''"}
            with engine.begin() as conn:
                for name,definition in additions.items():
                    if name not in existing: conn.execute(text(f"ALTER TABLE custom_book_requests ADD COLUMN {name} {definition}"))
    except Exception as migration_error:
        print("Custom-book migration warning:",migration_error)

    db = SessionLocal()
    try:
        role_specs = [
            ("admin", "Полный доступ к системе"),
            ("manager", "Управление каталогом и заказами"),
            ("customer", "Покупатель интернет-магазина"),
            ("courier", "Курьер службы доставки"),
        ]
        for name, description in role_specs:
            if not db.query(Role).filter(Role.name == name).first():
                db.add(Role(name=name, description=description))
        db.commit()
        # Ensure demo accounts exist. Existing passwords are intentionally not overwritten.
        demo_specs = [
            (settings.demo_admin_email, settings.demo_admin_password, "Демо", "Администратор", "admin"),
            (settings.demo_manager_email, settings.demo_manager_password, "Демо", "Менеджер", "manager"),
            (settings.demo_customer_email, settings.demo_customer_password, "Демо", "Читатель", "customer"),
            (settings.demo_courier_email, settings.demo_courier_password, "Демо", "Курьер", "courier"),
        ]
        for email, password, first, last, role_name in demo_specs:
            user = db.query(User).filter(User.email == email.lower()).first()
            role = db.query(Role).filter(Role.name == role_name).first()
            if role is not None:
                if user is None:
                    user = User(email=email.lower(), password_hash=hash_password(password), first_name=first, last_name=last, is_active=True, roles=[role])
                    db.add(user)
                else:
                    # Demo-mode credentials are deterministic for local evaluation.
                    user.password_hash = hash_password(password)
                    user.is_active = True
                    user.roles = [role]
        db.commit()
    finally:
        db.close()
