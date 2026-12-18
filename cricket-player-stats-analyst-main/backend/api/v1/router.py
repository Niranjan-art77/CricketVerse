from fastapi import APIRouter

from backend.api.v1.routes import (
    cricket,
    data_sources,
    health,
    imports,
    matches,
    players,
    records,
    teams,
)

router = APIRouter()
router.include_router(health.router)
router.include_router(cricket.router)
router.include_router(players.router)
router.include_router(teams.router)
router.include_router(records.router)
router.include_router(imports.router)
router.include_router(data_sources.router)
router.include_router(matches.router)
