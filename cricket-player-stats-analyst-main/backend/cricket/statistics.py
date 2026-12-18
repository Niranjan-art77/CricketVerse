from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend.cricket.intelligence_models import (
    BattingInnings,
    BowlingInnings,
    DataVerificationStatus,
    FieldingPerformance,
    PlayerCareerStatistics,
    StatisticsScope,
)
from backend.cricket.models import Match, MatchPlayer


def _scope_statistics(
    db: Session,
    player_id: int,
    scope: StatisticsScope,
    format_id: int | None,
    competition_id: int | None,
    season_id: int | None,
) -> PlayerCareerStatistics | None:
    query = db.query(PlayerCareerStatistics).filter(
        PlayerCareerStatistics.player_id == player_id,
        PlayerCareerStatistics.scope == scope,
    )
    if format_id is None:
        query = query.filter(PlayerCareerStatistics.format_id.is_(None))
    else:
        query = query.filter(PlayerCareerStatistics.format_id == format_id)
    if competition_id is None:
        query = query.filter(PlayerCareerStatistics.competition_id.is_(None))
    else:
        query = query.filter(PlayerCareerStatistics.competition_id == competition_id)
    if season_id is None:
        query = query.filter(PlayerCareerStatistics.season_id.is_(None))
    else:
        query = query.filter(PlayerCareerStatistics.season_id == season_id)
    return query.first()


def rebuild_player_statistics(
    db: Session,
    player_id: int,
    *,
    format_id: int | None = None,
    competition_id: int | None = None,
    season_id: int | None = None,
    include_career: bool = True,
) -> list[PlayerCareerStatistics]:
    scopes = []
    if include_career:
        scopes.append((StatisticsScope.CAREER, None, None, None))
    if format_id is not None:
        scopes.append((StatisticsScope.FORMAT, format_id, None, None))
    if competition_id is not None:
        scopes.append(
            (StatisticsScope.COMPETITION, format_id, competition_id, None)
        )
    if season_id is not None:
        scopes.append((StatisticsScope.SEASON, format_id, competition_id, season_id))
    updated: list[PlayerCareerStatistics] = []

    for scope, scoped_format_id, scoped_competition_id, scoped_season_id in scopes:
        bat_query = db.query(BattingInnings).join(
            Match, Match.id == BattingInnings.match_id
        ).filter(BattingInnings.player_id == player_id)
        bowl_query = db.query(BowlingInnings).join(
            Match, Match.id == BowlingInnings.match_id
        ).filter(BowlingInnings.player_id == player_id)
        field_query = db.query(FieldingPerformance).filter(
            FieldingPerformance.player_id == player_id
        )
        if any(
            value is not None
            for value in (scoped_format_id, scoped_competition_id, scoped_season_id)
        ):
            if scoped_format_id is not None:
                bat_query = bat_query.filter(Match.format_id == scoped_format_id)
                bowl_query = bowl_query.filter(Match.format_id == scoped_format_id)
            if scoped_competition_id is not None:
                bat_query = bat_query.filter(Match.competition_id == scoped_competition_id)
                bowl_query = bowl_query.filter(Match.competition_id == scoped_competition_id)
            if scoped_season_id is not None:
                bat_query = bat_query.filter(Match.season_id == scoped_season_id)
                bowl_query = bowl_query.filter(Match.season_id == scoped_season_id)
            field_query = field_query.join(
                Match, Match.id == FieldingPerformance.match_id
            )
            if scoped_format_id is not None:
                field_query = field_query.filter(Match.format_id == scoped_format_id)
            if scoped_competition_id is not None:
                field_query = field_query.filter(Match.competition_id == scoped_competition_id)
            if scoped_season_id is not None:
                field_query = field_query.filter(Match.season_id == scoped_season_id)

        batting = bat_query.all()
        bowling = bowl_query.all()
        fielding = field_query.all()
        if not batting and not bowling and not fielding:
            continue
        appearances_query = db.query(MatchPlayer.match_id).filter(
            MatchPlayer.player_id == player_id
        )
        if any(
            value is not None
            for value in (scoped_format_id, scoped_competition_id, scoped_season_id)
        ):
            appearances_query = appearances_query.join(
                Match, Match.id == MatchPlayer.match_id
            )
            if scoped_format_id is not None:
                appearances_query = appearances_query.filter(
                    Match.format_id == scoped_format_id
                )
            if scoped_competition_id is not None:
                appearances_query = appearances_query.filter(
                    Match.competition_id == scoped_competition_id
                )
            if scoped_season_id is not None:
                appearances_query = appearances_query.filter(
                    Match.season_id == scoped_season_id
                )
        appearance_match_ids = {match_id for (match_id,) in appearances_query.all()}
        appearance_match_ids.update(item.match_id for item in batting)
        appearance_match_ids.update(item.match_id for item in bowling)
        appearance_match_ids.update(item.match_id for item in fielding)

        row = _scope_statistics(
            db,
            player_id,
            scope,
            scoped_format_id,
            scoped_competition_id,
            scoped_season_id,
        )
        if row is None:
            row = PlayerCareerStatistics(
                player_id=player_id,
                scope=scope,
                format_id=scoped_format_id,
                competition_id=scoped_competition_id,
                season_id=scoped_season_id,
                data_status=DataVerificationStatus.UNVERIFIED,
            )
            db.add(row)

        runs = sum(item.runs or 0 for item in batting)
        batting_innings = len(batting)
        not_outs = sum(bool(item.not_out) for item in batting)
        dismissed_innings = batting_innings - not_outs
        balls_faced = sum(item.balls or 0 for item in batting)
        wickets = sum(item.wickets or 0 for item in bowling)
        balls_bowled = sum(item.balls_bowled or 0 for item in bowling)
        runs_conceded = sum(item.runs_conceded or 0 for item in bowling)
        best_bowling = sorted(
            bowling,
            key=lambda item: (item.wickets or 0, -(item.runs_conceded or 0)),
            reverse=True,
        )
        statuses = [
            item.data_status
            for item in (*batting, *bowling, *fielding)
        ]
        all_verified = bool(statuses) and all(
            value == DataVerificationStatus.VERIFIED for value in statuses
        )

        row.batting_matches = len(appearance_match_ids)
        row.batting_innings = batting_innings
        row.runs = runs
        row.highest_score = max((item.runs for item in batting), default=0) if batting else None
        row.batting_average = round(runs / dismissed_innings, 3) if dismissed_innings else None
        row.batting_strike_rate = round(100 * runs / balls_faced, 3) if balls_faced else None
        row.centuries = sum((item.runs or 0) >= 100 for item in batting)
        row.half_centuries = sum(50 <= (item.runs or 0) < 100 for item in batting)
        row.fours = sum(item.fours or 0 for item in batting)
        row.sixes = sum(item.sixes or 0 for item in batting)
        row.not_outs = not_outs
        row.bowling_matches = len({item.match_id for item in bowling}) if bowling else 0
        row.bowling_innings = len(bowling)
        row.overs = balls_bowled // 6 + (balls_bowled % 6) / 10
        row.maidens = sum(item.maidens or 0 for item in bowling)
        row.runs_conceded = runs_conceded
        row.wickets = wickets
        row.bowling_average = round(runs_conceded / wickets, 3) if wickets else None
        row.economy = round(runs_conceded * 6 / balls_bowled, 3) if balls_bowled else None
        row.bowling_strike_rate = round(balls_bowled / wickets, 3) if wickets else None
        row.best_bowling_wickets = best_bowling[0].wickets if best_bowling else None
        row.best_bowling_runs = best_bowling[0].runs_conceded if best_bowling else None
        row.best_bowling_overs = best_bowling[0].overs if best_bowling else None
        row.five_wicket_hauls = sum((item.wickets or 0) >= 5 for item in bowling)
        row.catches = sum(item.catches or 0 for item in fielding)
        row.stumpings = sum(item.stumpings or 0 for item in fielding)
        row.run_outs = sum(item.run_outs or 0 for item in fielding)
        row.data_status = (
            DataVerificationStatus.VERIFIED
            if all_verified
            else DataVerificationStatus.INCOMPLETE
        )
        source_names = {
            item.source_name
            for item in (*batting, *bowling, *fielding)
            if item.source_name
        }
        source_urls = {
            item.source_url
            for item in (*batting, *bowling)
            if item.source_url
        }
        row.source_name = (
            next(iter(source_names)) if len(source_names) == 1
            else "multiple sources" if source_names
            else None
        )
        row.source_url = next(iter(source_urls)) if len(source_urls) == 1 else None
        row.last_verified_at = datetime.now(timezone.utc) if all_verified else None
        row.updated_at = datetime.now(timezone.utc)
        updated.append(row)

    db.flush()
    return updated
