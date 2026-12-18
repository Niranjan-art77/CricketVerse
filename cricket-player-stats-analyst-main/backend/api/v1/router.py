from fastapi import APIRouter

from backend.api.v1.routes import cricket, health

router = APIRouter()
router.include_router(health.router)
router.include_router(cricket.router)
