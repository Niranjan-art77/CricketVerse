from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.cricket import models, schemas

router = APIRouter(prefix="/cricket", tags=["cricket"])


def paginate(limit: int = Query(default=100, ge=1, le=500), offset: int = Query(default=0, ge=0)):
    return limit, offset


@router.post("/players", response_model=schemas.PlayerRead, status_code=status.HTTP_201_CREATED)
def create_player(payload: schemas.PlayerCreate, db: Session = Depends(get_db)):
    item = models.Player(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/players", response_model=list[schemas.PlayerRead])
def list_players(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    return db.query(models.Player).order_by(models.Player.id).offset(offset).limit(limit).all()


@router.post("/teams", response_model=schemas.TeamRead, status_code=status.HTTP_201_CREATED)
def create_team(payload: schemas.TeamCreate, db: Session = Depends(get_db)):
    item = models.Team(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/teams", response_model=list[schemas.TeamRead])
def list_teams(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    return db.query(models.Team).order_by(models.Team.id).offset(offset).limit(limit).all()


@router.post("/formats", response_model=schemas.FormatRead, status_code=status.HTTP_201_CREATED)
def create_format(payload: schemas.FormatCreate, db: Session = Depends(get_db)):
    item = models.Format(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/formats", response_model=list[schemas.FormatRead])
def list_formats(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    return db.query(models.Format).order_by(models.Format.id).offset(offset).limit(limit).all()


@router.post("/competitions", response_model=schemas.CompetitionRead, status_code=status.HTTP_201_CREATED)
def create_competition(payload: schemas.CompetitionCreate, db: Session = Depends(get_db)):
    if payload.format_id is not None:
        exists = db.get(models.Format, payload.format_id)
        if exists is None:
            raise HTTPException(status_code=404, detail="Format not found")
    item = models.Competition(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/competitions", response_model=list[schemas.CompetitionRead])
def list_competitions(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    return db.query(models.Competition).order_by(models.Competition.id).offset(offset).limit(limit).all()


@router.post("/seasons", response_model=schemas.SeasonRead, status_code=status.HTTP_201_CREATED)
def create_season(payload: schemas.SeasonCreate, db: Session = Depends(get_db)):
    if db.get(models.Competition, payload.competition_id) is None:
        raise HTTPException(status_code=404, detail="Competition not found")
    item = models.Season(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/seasons", response_model=list[schemas.SeasonRead])
def list_seasons(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    return db.query(models.Season).order_by(models.Season.id).offset(offset).limit(limit).all()


@router.post("/matches", response_model=schemas.MatchRead, status_code=status.HTTP_201_CREATED)
def create_match(payload: schemas.MatchCreate, db: Session = Depends(get_db)):
    refs = (
        (models.Competition, payload.competition_id, "Competition"),
        (models.Season, payload.season_id, "Season"),
        (models.Format, payload.format_id, "Format"),
        (models.Team, payload.home_team_id, "Home team"),
        (models.Team, payload.away_team_id, "Away team"),
    )
    for model, identifier, label in refs:
        if identifier is not None and db.get(model, identifier) is None:
            raise HTTPException(status_code=404, detail=f"{label} not found")
    item = models.Match(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/matches", response_model=list[schemas.MatchRead])
def list_matches(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    return db.query(models.Match).order_by(models.Match.id).offset(offset).limit(limit).all()
