from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import case
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.cricket import models
from backend.cricket.intelligence_models import (
    BattingInnings,
    DataVerificationStatus,
    MatchInnings,
    PlayerCareerStatistics,
    Partnership,
    StatisticsScope,
)

router = APIRouter(prefix="/records", tags=["records"])

SUPPORTED_METRICS = {
    "highest_run_scorers": ("runs", True, "batting_matches"),
    "highest_wicket_takers": ("wickets", True, "bowling_matches"),
    "most_centuries": ("centuries", True, "batting_matches"),
    "best_batting_averages": ("batting_average", True, "batting_matches"),
    "highest_strike_rates": ("batting_strike_rate", True, "batting_matches"),
    "best_bowling_averages": ("bowling_average", False, "bowling_matches"),
    "most_five_wicket_hauls": ("five_wicket_hauls", True, "bowling_matches"),
    "highest_individual_scores": ("highest_score", True, "batting_matches"),
}


@router.get("/team-innings")
def team_innings_records(
    metric: str = Query("highest_total", pattern="^(highest_total|lowest_total)$"),
    format: str | None = None,
    competition_id: int | None = None,
    season_id: int | None = None,
    gender: models.Gender | None = None,
    team_id: int | None = None,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = (
        db.query(MatchInnings, models.Match, models.Team)
        .join(models.Match, models.Match.id == MatchInnings.match_id)
        .join(models.Team, models.Team.id == MatchInnings.batting_team_id)
        .filter(MatchInnings.data_status == DataVerificationStatus.VERIFIED)
    )
    if format:
        query = query.join(models.Format).filter(
            models.Format.code == format.upper()
        )
    if competition_id is not None:
        query = query.filter(models.Match.competition_id == competition_id)
    if season_id is not None:
        query = query.filter(models.Match.season_id == season_id)
    if gender is not None:
        query = query.filter(models.Match.gender == gender)
    if team_id is not None:
        query = query.filter(MatchInnings.batting_team_id == team_id)
    if metric == "lowest_total":
        query = query.filter(MatchInnings.total_runs > 0).order_by(
            MatchInnings.total_runs.asc()
        )
    else:
        query = query.order_by(MatchInnings.total_runs.desc())
    return [
        {
            "team_id": team.id,
            "team_name": team.name,
            "match_id": match.id,
            "competition_id": match.competition_id,
            "format_id": match.format_id,
            "gender": match.gender.value,
            "innings_number": innings.innings_number,
            "runs": innings.total_runs,
            "wickets": innings.wickets,
            "legal_balls": innings.legal_balls,
            "extras": innings.extras,
            "is_super_over": innings.is_super_over,
            "data_status": innings.data_status.value,
            "source_name": innings.source_name,
            "source_url": match.source_url,
        }
        for innings, match, team in query.limit(limit).all()
    ]


@router.get("/leaderboards")
def get_leaderboard(
    metric: str = Query(...),
    format: str | None = None,
    gender: models.Gender | None = None,
    competition_id: int | None = None,
    season_id: int | None = None,
    minimum_matches: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    if metric != "best_bowling_figures" and metric not in SUPPORTED_METRICS:
        raise HTTPException(status_code=422, detail=f"Unsupported metric: {metric}")

    query = db.query(PlayerCareerStatistics).filter(
        PlayerCareerStatistics.data_status == DataVerificationStatus.VERIFIED
    )
    if season_id is not None:
        query = query.filter(
            PlayerCareerStatistics.scope == StatisticsScope.SEASON,
            PlayerCareerStatistics.season_id == season_id,
        )
        if competition_id is not None:
            query = query.filter(PlayerCareerStatistics.competition_id == competition_id)
        if format:
            query = query.join(
                models.Format,
                models.Format.id == PlayerCareerStatistics.format_id,
            ).filter(models.Format.code == format.upper())
    elif competition_id is not None:
        query = query.filter(
            PlayerCareerStatistics.scope == StatisticsScope.COMPETITION,
            PlayerCareerStatistics.competition_id == competition_id,
        )
        if format:
            query = query.join(
                models.Format,
                models.Format.id == PlayerCareerStatistics.format_id,
            ).filter(models.Format.code == format.upper())
    elif format:
        query = query.join(
            models.Format,
            models.Format.id == PlayerCareerStatistics.format_id,
        ).filter(
            models.Format.code == format.upper(),
            PlayerCareerStatistics.scope.in_(
                (StatisticsScope.FORMAT, StatisticsScope.CAREER)
            ),
        )
    else:
        query = query.filter(PlayerCareerStatistics.scope == StatisticsScope.CAREER)

    if gender is not None:
        query = query.join(
            models.Player,
            models.Player.id == PlayerCareerStatistics.player_id,
        ).filter(models.Player.gender == gender)

    def preferred_rows(candidate_query):
        rows = candidate_query.order_by(
            case(
                (PlayerCareerStatistics.scope == StatisticsScope.FORMAT, 0),
                else_=1,
            ),
            PlayerCareerStatistics.player_id.asc(),
        ).all()
        selected = {}
        for row in rows:
            current = selected.get(row.player_id)
            if current is None or (
                row.scope == StatisticsScope.FORMAT
                and current.scope != StatisticsScope.FORMAT
            ):
                selected[row.player_id] = row
        return list(selected.values())

    if metric == "best_bowling_figures":
        query = query.filter(
            PlayerCareerStatistics.best_bowling_wickets.isnot(None),
            PlayerCareerStatistics.best_bowling_runs.isnot(None),
            PlayerCareerStatistics.best_bowling_wickets > 0,
        )
        if minimum_matches > 0:
            query = query.filter(
                PlayerCareerStatistics.bowling_matches >= minimum_matches
            )
        rows = preferred_rows(query)
        rows.sort(
            key=lambda row: (
                -(row.best_bowling_wickets or 0),
                row.best_bowling_runs or 0,
                row.player_id,
            )
        )
        return [
            {
                "player_id": row.player_id,
                "metric": metric,
                "wickets": row.best_bowling_wickets,
                "runs": row.best_bowling_runs,
                "overs": row.best_bowling_overs,
                "format_id": row.format_id,
                "competition_id": row.competition_id,
                "data_status": row.data_status.value,
                "source_name": row.source_name,
                "source_url": row.source_url,
            }
            for row in rows[:limit]
        ]

    column_name, descending, matches_column = SUPPORTED_METRICS[metric]
    column = getattr(PlayerCareerStatistics, column_name)
    qualifying_matches = getattr(PlayerCareerStatistics, matches_column)
    query = query.filter(column.isnot(None))
    if minimum_matches > 0:
        query = query.filter(qualifying_matches >= minimum_matches)
    if metric == "best_bowling_averages":
        query = query.filter(PlayerCareerStatistics.wickets > 0)
    rows = preferred_rows(query)
    rows.sort(key=lambda row: row.player_id)
    rows.sort(key=lambda row: getattr(row, column_name), reverse=descending)
    return [
        {
            "player_id": row.player_id,
            "metric": column_name,
            "value": getattr(row, column_name),
            "format_id": row.format_id,
            "competition_id": row.competition_id,
            "season_id": row.season_id,
            "data_status": row.data_status.value,
            "source_name": row.source_name,
            "source_url": row.source_url,
        }
        for row in rows[:limit]
    ]


@router.get("/fastest-centuries")
def fastest_centuries(
    format: str | None = None,
    gender: models.Gender | None = None,
    competition_id: int | None = None,
    season_id: int | None = None,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = (
        db.query(BattingInnings, models.Player, models.Match)
        .join(models.Player, models.Player.id == BattingInnings.player_id)
        .join(models.Match, models.Match.id == BattingInnings.match_id)
        .filter(
            BattingInnings.data_status == DataVerificationStatus.VERIFIED,
            BattingInnings.runs >= 100,
            BattingInnings.balls > 0,
        )
    )
    if format:
        query = query.join(models.Format).filter(models.Format.code == format.upper())
    if competition_id is not None:
        query = query.filter(models.Match.competition_id == competition_id)
    if season_id is not None:
        query = query.filter(models.Match.season_id == season_id)
    if gender is not None:
        query = query.filter(models.Player.gender == gender)
    return [
        {
            "player_id": player.id,
            "player_name": player.full_name,
            "match_id": match.id,
            "format_id": match.format_id,
            "runs": innings.runs,
            "balls": innings.balls,
            "not_out": innings.not_out,
            "data_status": innings.data_status.value,
            "source_name": innings.source_name,
            "source_url": match.source_url,
        }
        for innings, player, match in query.order_by(
            BattingInnings.balls.asc(),
            BattingInnings.runs.desc(),
        ).limit(limit).all()
    ]


@router.get("/partnerships")
def best_partnerships(
    format: str | None = None,
    gender: models.Gender | None = None,
    competition_id: int | None = None,
    season_id: int | None = None,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Partnership, models.Match)
        .join(models.Match, models.Match.id == Partnership.match_id)
        .filter(Partnership.data_status == DataVerificationStatus.VERIFIED)
    )
    if format:
        query = query.join(models.Format).filter(models.Format.code == format.upper())
    if competition_id is not None:
        query = query.filter(models.Match.competition_id == competition_id)
    if season_id is not None:
        query = query.filter(models.Match.season_id == season_id)
    if gender is not None:
        query = query.filter(models.Match.gender == gender)
    return [
        {
            "match_id": match.id,
            "innings_number": partnership.innings_number,
            "partnership_number": partnership.partnership_number,
            "player_a_id": partnership.player_a_id,
            "player_b_id": partnership.player_b_id,
            "runs": partnership.runs,
            "balls": partnership.balls,
            "wickets": partnership.wickets,
            "data_status": partnership.data_status.value,
            "source_name": partnership.source_name,
            "source_url": match.source_url,
        }
        for partnership, match in query.order_by(
            Partnership.runs.desc(),
            Partnership.balls.asc(),
        ).limit(limit).all()
    ]
