from fastapi import APIRouter
from app.api.routes.health import router as health_router
from app.api.routes.catalog import router as catalog_router
from app.api.routes.auth import router as auth_router
from app.api.routes.users import router as users_router
from app.api.routes.orders import router as orders_router
from app.api.routes.engagement import router as engagement_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(catalog_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(orders_router)
api_router.include_router(engagement_router)
from app.api.routes.admin_tools import router as admin_tools_router
api_router.include_router(admin_tools_router)

from app.api.routes.first_admin import router as first_admin_router
api_router.include_router(first_admin_router)

from app.api.routes.delivery import router as delivery_router
api_router.include_router(delivery_router)

from app.api.routes.logistics import router as logistics_router
api_router.include_router(logistics_router)

from app.api.routes.custom_books import router as custom_books_router
api_router.include_router(custom_books_router)

from app.api.routes.book_studio import router as book_studio_router
api_router.include_router(book_studio_router)

from app.api.routes.book_assembly import router as book_assembly_router
api_router.include_router(book_assembly_router)
