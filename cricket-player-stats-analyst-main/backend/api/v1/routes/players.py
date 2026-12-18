from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import asc, desc
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.cricket import models
from backend.cricket.intelligence_models import PlayerCareerStatistics, PlayerMilestone, PlayerProfile, StatisticsScope
from backend.cricket.schemas import MatchDetailRead, PlayerReadDetailed, PlayerStatisticsRead

router = APIRouter(prefix="/players", tags=["players"])


def _filter_players(
    query,
    db: Session,
    country: str | None,
    gender: models.Gender | None,
    role: models.PlayingRole | None,
    status: models.PlayerStatus | None,
    format: str | None,
    competition: str | None,
    batting_style: str | None,
    bowling_style: str | None,
):
    if country:
        query = query.filter(models.Player.country_code == country.upper())
    if gender:
        query = query.filter(models.Player.gender == gender)
    if role:
        query = query.filter(PlayerProfile.playing_role == role)
    if status:
        query = query.filter(PlayerProfile.status == status)
    if format:
        format_ids = db.query(models.Format.id).filter(
            models.Format.code == format.upper()
        ).subquery()
        player_ids = db.query(PlayerCareerStatistics.player_id).filter(
            PlayerCareerStatistics.format_id.in_(format_ids)
        )
        query = query.filter(models.Player.id.in_(player_ids))
    if competition:
        competition_ids = db.query(models.Competition.id).filter(
            models.Competition.name.ilike(f"%{competition}%")
        ).subquery()
        player_ids = db.query(PlayerCareerStatistics.player_id).filter(
            PlayerCareerStatistics.competition_id.in_(competition_ids)
        )
        query = query.filter(models.Player.id.in_(player_ids))
    if batting_style:
        query = query.filter(PlayerProfile.batting_style.ilike(f"%{batting_style}%"))
    if bowling_style:
        query = query.filter(PlayerProfile.bowling_style.ilike(f"%{bowling_style}%"))
    return query


def _sort_players(query, sort_by: str, sort_order: str):
    sort_column = {
        "full_name": models.Player.full_name,
        "id": models.Player.id,
        "country_code": models.Player.country_code,
        "gender": models.Player.gender,
    }[sort_by]
    return query.order_by(desc(sort_column) if sort_order == "desc" else asc(sort_column))


@router.get("/search", response_model=list[PlayerReadDetailed])
def search_players(
    q: str = Query(min_length=1),
    country: str | None = None,
    gender: models.Gender | None = None,
    role: models.PlayingRole | None = None,
    status: models.PlayerStatus | None = None,
    format: str | None = None,
    competition: str | None = None,
    batting_style: str | None = None,
    bowling_style: str | None = None,
    sort_by: str = Query("full_name", pattern="^(full_name|id|country_code|gender)$"),
    sort_order: str = Query("asc", pattern="^(asc|desc)$"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(models.Player).join(models.Player.profile, isouter=True)
    query = query.filter(models.Player.full_name.ilike(f"%{q}%"))
    query = _filter_players(
        query,
        db,
        country,
        gender,
        role,
        status,
        format,
        competition,
        batting_style,
        bowling_style,
    )
    return _sort_players(query.distinct(), sort_by, sort_order).offset(offset).limit(limit).all()


@router.get("", response_model=list[PlayerReadDetailed])
def list_players(
    country: str | None = None,
    gender: models.Gender | None = None,
    role: models.PlayingRole | None = None,
    status: models.PlayerStatus | None = None,
    format: str | None = None,
    competition: str | None = None,
    batting_style: str | None = None,
    bowling_style: str | None = None,
    sort_by: str = Query("full_name", pattern="^(full_name|id|country_code|gender)$"),
    sort_order: str = Query("asc", pattern="^(asc|desc)$"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(models.Player).join(models.Player.profile, isouter=True)
    query = _filter_players(
        query,
        db,
        country,
        gender,
        role,
        status,
        format,
        competition,
        batting_style,
        bowling_style,
    )
    query = _sort_players(query, sort_by, sort_order)
    return query.distinct().offset(offset).limit(limit).all()


@router.get("/{player_id}", response_model=PlayerReadDetailed)
def get_player(player_id: int, db: Session = Depends(get_db)):
    player = db.get(models.Player, player_id)
    if player is None:
        raise HTTPException(status_code=404, detail="Player not found")
    return player


@router.get("/{player_id}/statistics", response_model=list[PlayerStatisticsRead])
def get_player_statistics(player_id: int, db: Session = Depends(get_db)):
    if db.get(models.Player, player_id) is None:
        raise HTTPException(status_code=404, detail="Player not found")
    return db.query(PlayerCareerStatistics).filter(PlayerCareerStatistics.player_id == player_id).all()


@router.get("/{player_id}/career", response_model=list[PlayerStatisticsRead])
def get_player_career(player_id: int, db: Session = Depends(get_db)):
    if db.get(models.Player, player_id) is None:
        raise HTTPException(status_code=404, detail="Player not found")
    return db.query(PlayerCareerStatistics).filter(
        PlayerCareerStatistics.player_id == player_id,
        PlayerCareerStatistics.scope == StatisticsScope.CAREER,
    ).all()


@router.get("/{player_id}/records")
def get_player_records(player_id: int, db: Session = Depends(get_db)):
    if db.get(models.Player, player_id) is None:
        raise HTTPException(status_code=404, detail="Player not found")
    return db.query(PlayerMilestone).filter(PlayerMilestone.player_id == player_id).all()


@router.get("/{player_id}/matches", response_model=list[MatchDetailRead])
def get_player_matches(
    player_id: int,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    if db.get(models.Player, player_id) is None:
        raise HTTPException(status_code=404, detail="Player not found")
    return (
        db.query(models.Match)
        .join(models.MatchPlayer, models.MatchPlayer.match_id == models.Match.id)
        .filter(models.MatchPlayer.player_id == player_id)
        .order_by(models.Match.match_date.desc().nullslast(), models.Match.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
