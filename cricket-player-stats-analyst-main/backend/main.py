from fastapi import FastAPI

from backend.api.v1.router import router as api_v1_router
from backend.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    version="1.0.0",
)
app.include_router(api_v1_router, prefix=settings.api_v1_prefix)
