from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.cricket import models
from backend.cricket.intelligence_models import (
    BattingInnings,
    BowlingInnings,
    DeliveryEvent,
    FieldingPerformance,
    MatchInnings,
    Partnership,
)
from backend.cricket.schemas import MatchDetailRead, MatchScorecardRead

router = APIRouter(prefix="/matches", tags=["matches"])


@router.get("/{match_id}", response_model=MatchDetailRead)
def get_match(match_id: int, db: Session = Depends(get_db)):
    match = db.get(models.Match, match_id)
    if match is None:
        raise HTTPException(status_code=404, detail="Match not found")
    return {
        "id": match.id,
        "external_id": match.external_id,
        "competition_id": match.competition_id,
        "season_id": match.season_id,
        "format_id": match.format_id,
        "home_team_id": match.home_team_id,
        "away_team_id": match.away_team_id,
        "venue_id": match.venue_id,
        "venue": match.venue,
        "match_date": match.match_date,
        "status": match.status.value,
        "gender": match.gender.value,
        "result": match.result,
        "outcome_details": match.outcome_details,
        "winner_team_id": match.winner_team_id,
        "player_of_match_id": match.player_of_match_id,
        "source_name": match.source_name,
        "source_url": match.source_url,
        "source_revision": match.source_revision,
        "data_status": match.data_status,
        "data_updated_at": match.data_updated_at,
        "created_at": match.created_at,
        "updated_at": match.updated_at,
    }


@router.get("/{match_id}/scorecard", response_model=MatchScorecardRead)
def get_match_scorecard(match_id: int, db: Session = Depends(get_db)):
    if db.get(models.Match, match_id) is None:
        raise HTTPException(status_code=404, detail="Match not found")
    batting = db.query(BattingInnings).filter_by(match_id=match_id).order_by(
        BattingInnings.innings_number, BattingInnings.id
    ).all()
    bowling = db.query(BowlingInnings).filter_by(match_id=match_id).order_by(
        BowlingInnings.innings_number, BowlingInnings.id
    ).all()
    fielding = db.query(FieldingPerformance).filter_by(match_id=match_id).all()
    partnerships = db.query(Partnership).filter_by(match_id=match_id).order_by(
        Partnership.innings_number, Partnership.partnership_number
    ).all()
    deliveries = db.query(DeliveryEvent).filter_by(match_id=match_id).order_by(
        DeliveryEvent.innings_number, DeliveryEvent.over_number, DeliveryEvent.delivery_number
    ).all()
    innings = db.query(MatchInnings).filter_by(match_id=match_id).order_by(
        MatchInnings.innings_number
    ).all()
    return {
        "match_id": match_id,
        "innings": innings,
        "batting": batting,
        "bowling": bowling,
        "fielding": fielding,
        "partnerships": partnerships,
        "deliveries": deliveries,
    }
