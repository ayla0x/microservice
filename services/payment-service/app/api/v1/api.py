from fastapi import APIRouter
from app.api.v1.routes.payments import router as payments_router

api_router = APIRouter()
api_router.include_router(payments_router)
