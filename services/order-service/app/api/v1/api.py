from fastapi import APIRouter
from app.api.v1.routes import orders, admin, internal

api_router = APIRouter()
api_router.include_router(orders.router)
api_router.include_router(admin.router)
api_router.include_router(internal.router)
