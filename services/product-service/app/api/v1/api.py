from fastapi import APIRouter
from app.api.v1.routes import products, internal

api_router = APIRouter()
api_router.include_router(products.router)
api_router.include_router(internal.router)
