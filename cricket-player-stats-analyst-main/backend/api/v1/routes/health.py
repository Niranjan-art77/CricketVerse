import logging

from fastapi import APIRouter
from fastapi import Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.core.config import CURRENT_SCHEMA_REVISION
from backend.core.database import get_db

router = APIRouter(prefix="/health", tags=["health"])
logger = logging.getLogger(__name__)


@router.get("")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "cricketverse"}


@router.get("/ready")
def readiness_check(db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        revision = db.execute(text("SELECT version_num FROM alembic_version")).scalar_one_or_none()
    except SQLAlchemyError as exc:
        logger.exception("Database readiness check failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable or schema migrations are not applied",
        ) from exc

    if revision != CURRENT_SCHEMA_REVISION:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Database schema is not current; apply migrations before serving "
                "database-backed requests"
            ),
        )

    return {
        "status": "ready",
        "database": "connected",
        "schema_revision": revision,
    }
