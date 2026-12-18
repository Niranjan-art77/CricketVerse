from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.cricket import models
from backend.cricket.schemas import (
    CompetitionRead,
    CountryRead,
    MatchRead,
    SeasonRead,
    TeamRead,
    VenueRead,
)

router = APIRouter(tags=["teams"])


@router.get("/teams", response_model=list[TeamRead])
def list_teams(
    country: str | None = None,
    gender: models.Gender | None = None,
    team_type: models.TeamType | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(models.Team)
    if country:
        query = query.filter(models.Team.country_code == country.upper())
    if gender:
        query = query.filter(models.Team.gender == gender)
    if team_type:
        query = query.filter(models.Team.team_type == team_type)
    return query.order_by(models.Team.name).offset(offset).limit(limit).all()


@router.get("/teams/{team_id}", response_model=TeamRead)
def get_team(team_id: int, db: Session = Depends(get_db)):
    team = db.get(models.Team, team_id)
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found")
    return team


@router.get("/teams/{team_id}/roster")
def get_team_roster(team_id: int, db: Session = Depends(get_db)):
    team = db.get(models.Team, team_id)
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found")
    memberships = db.query(models.TeamMembership).filter(models.TeamMembership.team_id == team_id).all()
    members = [
        {
            "player_id": membership.player_id,
            "full_name": membership.player.full_name,
            "start_date": membership.start_date,
            "end_date": membership.end_date,
            "source": "team_membership",
        }
        for membership in memberships
    ]
    if not memberships:
        historical_players = (
            db.query(models.Player)
            .join(
                models.MatchPlayer,
                models.MatchPlayer.player_id == models.Player.id,
            )
            .filter(models.MatchPlayer.team_id == team_id)
            .distinct()
            .order_by(models.Player.full_name)
            .all()
        )
        members = [
            {
                "player_id": player.id,
                "full_name": player.full_name,
                "start_date": None,
                "end_date": None,
                "source": "historical_match_appearance",
            }
            for player in historical_players
        ]
    return {
        "team": {
            "id": team.id,
            "name": team.name,
            "short_name": team.short_name,
            "country_code": team.country_code,
            "gender": team.gender.value,
            "team_type": team.team_type.value,
        },
        "members": members,
    }


@router.get("/competitions", response_model=list[CompetitionRead])
def list_competitions(
    gender: models.Gender | None = None,
    format: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(models.Competition)
    if gender:
        query = query.filter(models.Competition.gender == gender)
    if format:
        query = query.join(models.Format).filter(models.Format.code == format.upper())
    return query.order_by(models.Competition.name).offset(offset).limit(limit).all()


@router.get("/competitions/{competition_id}", response_model=CompetitionRead)
def get_competition(competition_id: int, db: Session = Depends(get_db)):
    competition = db.get(models.Competition, competition_id)
    if competition is None:
        raise HTTPException(status_code=404, detail="Competition not found")
    return competition


@router.get("/seasons", response_model=list[SeasonRead])
def list_seasons(
    competition_id: int | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(models.Season)
    if competition_id is not None:
        query = query.filter(models.Season.competition_id == competition_id)
    return query.order_by(models.Season.name).offset(offset).limit(limit).all()


@router.get("/seasons/{season_id}", response_model=SeasonRead)
def get_season(season_id: int, db: Session = Depends(get_db)):
    season = db.get(models.Season, season_id)
    if season is None:
        raise HTTPException(status_code=404, detail="Season not found")
    return season


@router.get("/matches", response_model=list[MatchRead])
def list_matches(
    gender: models.Gender | None = None,
    format: str | None = None,
    competition_id: int | None = None,
    season_id: int | None = None,
    team_id: int | None = None,
    status: models.MatchStatus | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    sort_by: str = Query("match_date", pattern="^(match_date|id|status)$"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(models.Match)
    if gender:
        query = query.filter(models.Match.gender == gender)
    if format:
        query = query.join(models.Format).filter(models.Format.code == format.upper())
    if competition_id is not None:
        query = query.filter(models.Match.competition_id == competition_id)
    if season_id is not None:
        query = query.filter(models.Match.season_id == season_id)
    if team_id is not None:
        query = query.filter(
            (models.Match.home_team_id == team_id)
            | (models.Match.away_team_id == team_id)
        )
    if status:
        query = query.filter(models.Match.status == status)
    if date_from:
        query = query.filter(models.Match.match_date >= date_from)
    if date_to:
        query = query.filter(models.Match.match_date <= date_to)
    sort_column = {
        "match_date": models.Match.match_date,
        "id": models.Match.id,
        "status": models.Match.status,
    }[sort_by]
    sort = sort_column.desc() if sort_order == "desc" else sort_column.asc()
    return query.order_by(sort.nullslast(), models.Match.id.desc()).offset(offset).limit(limit).all()


@router.get("/venues", response_model=list[VenueRead])
def list_venues(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    from backend.cricket.intelligence_models import Venue
    return db.query(Venue).order_by(Venue.name).offset(offset).limit(limit).all()


@router.get("/countries", response_model=list[CountryRead])
def list_countries(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    from backend.cricket.intelligence_models import Country
    return db.query(Country).order_by(Country.name).offset(offset).limit(limit).all()
