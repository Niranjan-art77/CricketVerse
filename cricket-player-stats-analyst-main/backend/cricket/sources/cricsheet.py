from __future__ import annotations

import hashlib
import json
import time
import zipfile
from collections import defaultdict
from datetime import date, datetime, timezone
from io import BytesIO
from typing import BinaryIO

import httpx
from sqlalchemy import func
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import Session

from backend.cricket import models
from backend.cricket.import_service import _get_or_create_player
from backend.cricket.intelligence_models import (
    BattingInnings,
    BowlingInnings,
    DataVerificationStatus,
    DeliveryEvent,
    FieldingPerformance,
    ImportBatch,
    ImportError,
    ImportStatus,
    MatchInnings,
    Partnership,
    Venue,
)
from backend.cricket.statistics import rebuild_player_statistics
from backend.cricket.sources.base import CricketDataSource


CRICSHEET_BASE_URL = "https://cricsheet.org"
CRICSHEET_LICENSE_URL = "https://cricsheet.org/licensing/"
ALLOWED_ARCHIVES = {
    "all_json",
    "tests_json",
    "odis_json",
    "t20s_json",
    "it20s_json",
    "all_female_json",
    "all_male_json",
    "recently_added_7_json",
    "recently_played_7_json",
}
FORMAT_LABELS = {
    "TEST": ("TEST", "Test"),
    "ODI": ("ODI", "One Day International"),
    "IT20": ("T20I", "Twenty20 International"),
    "T20": ("T20", "Twenty20"),
    "MDM": ("MDM", "Multi-day"),
    "ODM": ("ODM", "One-day domestic"),
}
NON_BOWLER_WICKETS = {
    "retired hurt",
    "retired out",
    "obstructing the field",
    "run out",
    "timed out",
    "handled the ball",
}
NOT_OUT_WICKETS = {"retired hurt"}


class CricsheetSource(CricketDataSource):
    name = "cricsheet"
    attribution = "Cricsheet match data and registers, Open Data Commons Attribution License (ODC-By) 1.0"
    license_url = CRICSHEET_LICENSE_URL
    coverage = (
        "Historical ball-by-ball JSON for selected men's and women's international and club competitions; "
        "coverage is incomplete and some matches are withheld."
    )

    def fetch_archive(self, archive: str = "recently_added_7_json") -> bytes:
        if archive not in ALLOWED_ARCHIVES:
            raise ValueError(f"Unsupported Cricsheet archive: {archive}")
        url = f"{CRICSHEET_BASE_URL}/downloads/{archive}.zip"
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                response = httpx.get(url, timeout=60, follow_redirects=True)
                response.raise_for_status()
                if not response.content.startswith(b"PK"):
                    raise ValueError("Cricsheet response was not a ZIP archive")
                return response.content
            except (httpx.HTTPError, ValueError) as exc:
                last_error = exc
                if attempt < 2:
                    time.sleep(2**attempt)
        raise RuntimeError(f"Unable to download Cricsheet archive: {last_error}") from last_error

    def ingest(self, db: Session, source: BinaryIO, *, filename: str):
        archive_bytes = source.read(512 * 1024 * 1024 + 1)
        if len(archive_bytes) > 512 * 1024 * 1024:
            raise ValueError("Cricsheet ZIP archive exceeds 512 MiB")
        if not archive_bytes.startswith(b"PK"):
            raise ValueError("Cricsheet import must be a ZIP archive")
        try:
            with zipfile.ZipFile(BytesIO(archive_bytes)) as archive:
                members = sorted(
                    (
                        item
                        for item in archive.infolist()
                        if not item.is_dir() and item.filename.lower().endswith(".json")
                    ),
                    key=lambda item: item.filename,
                )
                if not members:
                    raise ValueError("Cricsheet ZIP contains no JSON match files")
                if len(members) > 25_000:
                    raise ValueError("Cricsheet ZIP contains more than 25,000 match files")
                if sum(member.file_size for member in members) > 2 * 1024 * 1024 * 1024:
                    raise ValueError("Cricsheet ZIP expands beyond the 2 GiB import limit")
                digest = hashlib.sha256()
                for member in members:
                    digest.update(member.filename.rsplit("/", 1)[-1].encode("utf-8"))
                    digest.update(b"\0")
                    if member.file_size > 50 * 1024 * 1024:
                        digest.update(f"oversize:{member.file_size}:{member.CRC}".encode("ascii"))
                        digest.update(b"\0")
                        continue
                    raw = archive.read(member)
                    try:
                        canonical = json.dumps(
                            json.loads(raw),
                            sort_keys=True,
                            ensure_ascii=False,
                            separators=(",", ":"),
                        ).encode("utf-8")
                    except (ValueError, UnicodeDecodeError):
                        canonical = raw
                    digest.update(canonical)
                    digest.update(b"\0")
                dataset_key = f"cricsheet:{digest.hexdigest()}"
        except zipfile.BadZipFile as exc:
            raise ValueError("Cricsheet import must be a valid ZIP archive") from exc
        existing_batch = db.query(ImportBatch).filter_by(dataset_key=dataset_key).first()
        if existing_batch is not None:
            return existing_batch
        batch = ImportBatch(
            name=filename,
            source_name=self.name,
            source_url=CRICSHEET_BASE_URL,
            file_format="cricsheet-json-zip",
            status=ImportStatus.VALIDATING,
            data_status=DataVerificationStatus.VERIFIED,
            dataset_key=dataset_key,
            freshness_at=datetime.now(timezone.utc),
        )
        db.add(batch)
        db.flush()

        processed = 0
        inserted = 0
        duplicates = 0
        rejected = 0
        has_incomplete_data = False
        affected_scopes: dict[tuple[int, int | None, int | None], set[int]] = defaultdict(set)
        try:
            with zipfile.ZipFile(BytesIO(archive_bytes)) as archive:
                batch.rows_total = len(members)
                for row_number, member in enumerate(members, start=1):
                    if member.file_size > 50 * 1024 * 1024:
                        self._add_error(
                            db, batch, row_number, "archive_member_too_large",
                            "JSON match member exceeds 50 MiB", {"member": member.filename},
                        )
                        rejected += 1
                        continue
                    try:
                        with db.begin_nested():
                            match_data = json.loads(archive.read(member))
                            (
                                result,
                                match_id,
                                format_id,
                                competition_id,
                                season_id,
                                match_incomplete,
                            ) = self._ingest_match(db, match_data, member.filename)
                        processed += 1
                        has_incomplete_data = has_incomplete_data or match_incomplete
                        if result == "duplicate":
                            duplicates += 1
                        else:
                            inserted += 1
                            player_ids = (
                                db.query(models.MatchPlayer.player_id)
                                .filter(models.MatchPlayer.match_id == match_id)
                                .all()
                            )
                            player_ids += (
                                db.query(BattingInnings.player_id)
                                .filter(BattingInnings.match_id == match_id)
                                .all()
                            )
                            player_ids += (
                                db.query(BowlingInnings.player_id)
                                .filter(BowlingInnings.match_id == match_id)
                                .all()
                            )
                            affected_scopes[
                                (format_id, competition_id, season_id)
                            ].update(player_id for (player_id,) in player_ids)
                    except (
                        ValueError,
                        KeyError,
                        TypeError,
                        json.JSONDecodeError,
                        zipfile.BadZipFile,
                        RuntimeError,
                        UnicodeDecodeError,
                        IntegrityError,
                        DataError,
                    ) as exc:
                        self._add_error(
                            db,
                            batch,
                            row_number,
                            "invalid_cricsheet_match",
                            (
                                f"Database validation failed ({type(exc).__name__})"
                                if isinstance(exc, (IntegrityError, DataError))
                                else str(exc)[:1000]
                            ),
                            {"member": member.filename},
                        )
                        rejected += 1

            affected_players = set().union(*affected_scopes.values()) if affected_scopes else set()
            for player_id in affected_players:
                rebuild_player_statistics(db, player_id)
            for (format_id, competition_id, season_id), player_ids in affected_scopes.items():
                for player_id in player_ids:
                    rebuild_player_statistics(
                        db,
                        player_id,
                        format_id=format_id,
                        competition_id=competition_id,
                        season_id=season_id,
                        include_career=False,
                    )

            batch.rows_accepted = inserted
            batch.duplicate_rows = duplicates
            batch.rows_rejected = rejected
            batch.status = ImportStatus.COMPLETED_WITH_ERRORS if rejected else ImportStatus.COMPLETED
            batch.data_status = (
                DataVerificationStatus.INCOMPLETE
                if has_incomplete_data or rejected
                else DataVerificationStatus.VERIFIED
            )
            batch.completed_at = datetime.now(timezone.utc)
            batch.summary = {
                "processed": processed,
                "inserted": inserted,
                "duplicates": duplicates,
                "rejected": rejected,
                "attribution": self.attribution,
                "license_url": self.license_url,
            }
            db.commit()
            db.refresh(batch)
            return batch
        except Exception as exc:
            db.rollback()
            failed_batch = ImportBatch(
                name=filename,
                source_name=self.name,
                source_url=CRICSHEET_BASE_URL,
                file_format="cricsheet-json-zip",
                status=ImportStatus.FAILED,
                data_status=DataVerificationStatus.UNVERIFIED,
                rows_total=processed,
                last_error=f"Import aborted ({type(exc).__name__})",
                retry_count=1,
                completed_at=datetime.now(timezone.utc),
            )
            db.add(failed_batch)
            db.commit()
            raise

    @staticmethod
    def _add_error(db, batch, row_number, code, message, raw_record):
        db.add(
            ImportError(
                batch_id=batch.id,
                row_number=row_number,
                entity_type="match",
                code=code,
                message=message,
                raw_record=raw_record,
            )
        )

    def _ingest_match(
        self, db: Session, payload: dict, member_name: str
    ) -> tuple[str, int, int, int | None, int | None, bool]:
        if not isinstance(payload, dict):
            raise ValueError("Match JSON must contain an object")
        info = payload.get("info")
        if not isinstance(info, dict):
            raise ValueError("Match JSON must include an info object")
        teams_names = info.get("teams")
        if not isinstance(teams_names, list) or len(teams_names) != 2:
            raise ValueError("Cricsheet match must contain exactly two teams")
        if not all(isinstance(name, str) and name.strip() for name in teams_names):
            raise ValueError("Cricsheet team names must be non-empty strings")
        registry = info.get("registry")
        if not isinstance(registry, dict):
            registry = {}
        registry_people = registry.get("people", {})
        if not isinstance(registry_people, dict):
            registry_people = {}
        people_ids = {name: str(identifier) for name, identifier in registry_people.items()}
        gender_text = str(info.get("gender", "")).lower()
        gender = models.Gender.WOMEN if gender_text == "female" else models.Gender.MEN if gender_text == "male" else models.Gender.UNKNOWN

        path_stem = member_name.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        external_id = f"cricsheet:{path_stem}"
        existing_match = db.query(models.Match).filter_by(external_id=external_id).first()
        if existing_match is not None:
            return (
                "duplicate",
                existing_match.id,
                existing_match.format_id,
                existing_match.competition_id,
                existing_match.season_id,
                existing_match.data_status != DataVerificationStatus.VERIFIED.value,
            )

        team_type_text = str(info.get("team_type", "")).lower()
        team_type = models.TeamType.INTERNATIONAL if team_type_text == "international" else models.TeamType.CLUB
        teams = [self._get_or_create_team(db, name, gender, team_type) for name in teams_names]

        match_type = str(info.get("match_type", "")).upper()
        format_code, format_name = FORMAT_LABELS.get(
            match_type,
            (match_type or "UNKNOWN", match_type or "Unknown"),
        )
        cricket_format = db.query(models.Format).filter_by(code=format_code).first()
        if cricket_format is None:
            cricket_format = models.Format(code=format_code, name=format_name)
            db.add(cricket_format)
            db.flush()

        event = info.get("event") or {}
        if isinstance(event, str):
            competition_name = event.strip()
            season_name = None
        elif isinstance(event, dict):
            competition_name = str(event.get("name") or "").strip() or None
            season_name = str(info.get("season") or "").strip() or None
        else:
            raise ValueError("Match event must be an object or name")
        competition = None
        season = None
        if competition_name:
            competition = db.query(models.Competition).filter_by(
                name=competition_name,
                gender=gender,
            ).first()
            if competition is None:
                competition = models.Competition(
                    name=competition_name,
                    format=cricket_format,
                    gender=gender,
                )
                db.add(competition)
                db.flush()
        if competition and season_name:
            season = db.query(models.Season).filter_by(
                competition_id=competition.id,
                name=season_name,
            ).first()
            if season is None:
                season = models.Season(competition_id=competition.id, name=season_name)
                db.add(season)
                db.flush()

        venue = self._get_or_create_venue(db, info)
        match_dates = info.get("dates") or []
        match_date = date.fromisoformat(str(match_dates[0])) if match_dates else None
        outcome = info.get("outcome") or {}
        if not isinstance(outcome, dict):
            raise ValueError("Match outcome must be an object")
        winner_name = outcome.get("winner")
        winner_team = next((team for team in teams if team.name == winner_name), None)
        missing = info.get("missing") or []
        data_status = (
            DataVerificationStatus.INCOMPLETE if missing else DataVerificationStatus.VERIFIED
        )
        match_status = models.MatchStatus.COMPLETED
        match = models.Match(
            external_id=external_id,
            competition_id=competition.id if competition else None,
            season_id=season.id if season else None,
            format_id=cricket_format.id,
            venue_id=venue.id if venue else None,
            venue=info.get("venue"),
            home_team_id=teams[0].id,
            away_team_id=teams[1].id,
            match_date=datetime.combine(match_date, datetime.min.time(), tzinfo=timezone.utc) if match_date else None,
            status=match_status,
            gender=gender,
            result=str(outcome.get("result") or ("winner" if winner_name else "unknown")),
            outcome_details=outcome,
            winner_team_id=winner_team.id if winner_team else None,
            source_name=self.name,
            source_url=CRICSHEET_BASE_URL,
            source_revision=int(payload.get("meta", {}).get("revision", 1)),
            data_status=data_status.value,
            data_updated_at=datetime.now(timezone.utc),
        )
        db.add(match)
        db.flush()

        player_map: dict[str, models.Player] = {}
        roster = info.get("players")
        if not isinstance(roster, dict):
            raise ValueError("Match players must map team names to player lists")
        for team_name, names in roster.items():
            if team_name not in teams_names:
                raise ValueError("Player roster contains an unrecognized team")
            if not isinstance(names, list) or not all(
                isinstance(name, str) and name.strip() for name in names
            ):
                raise ValueError("Each team roster must contain non-empty player names")
            team = next((candidate for candidate in teams if candidate.name == team_name), None)
            for name in names:
                player = _get_or_create_player(
                    db,
                    name,
                    gender,
                    people_ids.get(name),
                    source_name=self.name,
                    incomplete=bool(missing),
                )
                player_map[name] = player
                if team and not db.query(models.MatchPlayer).filter_by(
                    match_id=match.id, team_id=team.id, player_id=player.id
                ).first():
                    db.add(models.MatchPlayer(match_id=match.id, team_id=team.id, player_id=player.id))

        player_of_match = info.get("player_of_match") or []
        if player_of_match:
            match.player_of_match_id = player_map.get(player_of_match[0], None).id if player_map.get(player_of_match[0]) else None

        self._ingest_innings(
            db,
            match,
            payload.get("innings") or [],
            teams,
            player_map,
            people_ids,
            data_status,
            int(info.get("balls_per_over", 6)),
        )
        db.flush()
        return (
            "inserted",
            match.id,
            cricket_format.id,
            competition.id if competition else None,
            season.id if season else None,
            bool(missing),
        )

    @staticmethod
    def _get_or_create_team(db, name, gender, team_type):
        team = db.query(models.Team).filter_by(name=name, gender=gender).first()
        if team is None:
            team = models.Team(
                name=name,
                gender=gender,
                team_type=team_type,
            )
            db.add(team)
            db.flush()
        return team

    @staticmethod
    def _get_or_create_venue(db, info):
        name = info.get("venue")
        if not name:
            return None
        registry = info.get("registry")
        if not isinstance(registry, dict):
            registry = {}
        venue_register = registry.get("venues", {})
        if not isinstance(venue_register, dict):
            venue_register = {}
        venue_id = venue_register.get(name)
        external_id = f"cricsheet:{venue_id}" if venue_id else None
        venue = None
        if external_id:
            venue = db.query(Venue).filter_by(external_id=external_id).first()
        if venue is None:
            venue_query = db.query(Venue).filter(
                func.lower(Venue.name) == name.lower()
            )
            city = info.get("city")
            if city:
                venue_query = venue_query.filter(
                    func.lower(Venue.city) == city.lower()
                )
            venue = venue_query.first()
        if venue is None:
            venue = Venue(name=name, city=info.get("city"), external_id=external_id)
            db.add(venue)
            db.flush()
        return venue

    def _ingest_innings(
        self, db, match, innings_data, teams, player_map, people_ids, data_status, balls_per_over
    ):
        if not isinstance(innings_data, list):
            raise ValueError("Match innings must be a list")
        if balls_per_over < 1 or balls_per_over > 12:
            raise ValueError("balls_per_over must be between 1 and 12")
        for innings_number, innings in enumerate(innings_data, start=1):
            if not isinstance(innings, dict):
                raise ValueError("Each innings must be an object")
            team = next((item for item in teams if item.name == innings.get("team")), None)
            if team is None:
                raise ValueError("Innings batting team is not one of the match teams")
            overs = innings.get("overs", [])
            if not isinstance(overs, list):
                raise ValueError("Innings overs must be a list")
            innings_summary = {"runs": 0, "wickets": 0, "legal_balls": 0, "extras": 0}
            batting_stats = defaultdict(lambda: {"runs": 0, "balls": 0, "fours": 0, "sixes": 0, "dismissal": None})
            bowling_stats = defaultdict(lambda: {"balls": 0, "runs": 0, "wickets": 0, "maidens": 0})
            fielding_stats = defaultdict(lambda: {"catches": 0, "stumpings": 0, "run_outs": 0})
            overs_bowling = defaultdict(lambda: {"legal": 0, "runs": 0})
            partnership = None
            partnership_number = 0
            for over in overs:
                if not isinstance(over, dict):
                    raise ValueError("Each over must be an object")
                over_number = int(over.get("over", 0))
                deliveries = over.get("deliveries", [])
                if not isinstance(deliveries, list):
                    raise ValueError("Over deliveries must be a list")
                for delivery_number, delivery in enumerate(deliveries, start=1):
                    if not isinstance(delivery, dict):
                        raise ValueError("Each delivery must be an object")
                    batter_name = delivery.get("batter")
                    bowler_name = delivery.get("bowler")
                    non_striker_name = delivery.get("non_striker")
                    if not batter_name or not bowler_name:
                        raise ValueError("Every delivery must identify a batter and bowler")
                    batter = self._player_for_name(db, batter_name, player_map, people_ids, match)
                    bowler = self._player_for_name(db, bowler_name, player_map, people_ids, match)
                    non_striker = (
                        self._player_for_name(db, non_striker_name, player_map, people_ids, match)
                        if non_striker_name
                        else None
                    )
                    runs = delivery.get("runs") or {}
                    extras = delivery.get("extras") or {}
                    if not isinstance(runs, dict) or not isinstance(extras, dict):
                        raise ValueError("Delivery runs and extras must be objects")
                    batter_runs = int(runs.get("batter", 0))
                    extras_total = sum(int(value) for value in extras.values())
                    computed_total = batter_runs + extras_total
                    total_runs = int(runs.get("total", computed_total))
                    if min(batter_runs, total_runs, extras_total) < 0:
                        raise ValueError("Delivery run counts cannot be negative")
                    if total_runs != computed_total:
                        raise ValueError("Delivery total does not match batter runs and extras")
                    extras_runs = max(0, total_runs - batter_runs)
                    illegal_delivery = "wides" in extras or "noballs" in extras or "no_ball" in extras
                    legal_ball = not illegal_delivery
                    innings_summary["runs"] += total_runs
                    innings_summary["extras"] += extras_runs
                    innings_summary["legal_balls"] += int(legal_ball)

                    batting = batting_stats[batter.id]
                    batting["runs"] += batter_runs
                    if "wides" not in extras:
                        batting["balls"] += 1
                    if batter_runs == 4 and not delivery.get("non_boundary", False):
                        batting["fours"] += 1
                    if batter_runs == 6 and not delivery.get("non_boundary", False):
                        batting["sixes"] += 1

                    bowling = bowling_stats[bowler.id]
                    if legal_ball:
                        bowling["balls"] += 1
                        overs_bowling[(bowler.id, over_number)]["legal"] += 1
                    bowler_runs = total_runs - int(extras.get("byes", 0)) - int(extras.get("legbyes", 0)) - int(extras.get("penalty", 0))
                    bowling["runs"] += max(0, bowler_runs)
                    overs_bowling[(bowler.id, over_number)]["runs"] += max(0, bowler_runs)

                    pair = tuple(sorted((batter.id, non_striker.id))) if non_striker else (batter.id, batter.id)
                    if partnership is None or partnership["pair"] != pair:
                        if partnership:
                            self._save_partnership(db, match, innings_number, partnership_number, partnership, data_status)
                        partnership_number += 1
                        partnership = {"pair": pair, "runs": 0, "balls": 0, "wickets": 0}
                    partnership["runs"] += total_runs
                    partnership["balls"] += int("wides" not in extras)

                    wicket_records = delivery.get("wickets") or []
                    if not isinstance(wicket_records, list) or not all(
                        isinstance(wicket, dict) for wicket in wicket_records
                    ):
                        raise ValueError("Delivery wickets must be a list of objects")
                    for wicket in wicket_records:
                        kind = str(wicket.get("kind", "")).lower()
                        if kind != "retired hurt":
                            innings_summary["wickets"] += 1
                        player_out = wicket.get("player_out")
                        dismissed = player_map.get(player_out)
                        if dismissed:
                            batting_stats[dismissed.id]["dismissal"] = kind
                        if kind not in NON_BOWLER_WICKETS:
                            bowling["wickets"] += 1
                        partnership["wickets"] += int(kind not in NOT_OUT_WICKETS)
                        self._add_fielders(fielding_stats, wicket, player_map)
                    db.add(
                        DeliveryEvent(
                            match_id=match.id,
                            innings_number=innings_number,
                            batting_team_id=team.id if team else None,
                            over_number=over_number,
                            delivery_number=delivery_number,
                            batter_id=batter.id,
                            bowler_id=bowler.id,
                            non_striker_id=non_striker.id if non_striker else None,
                            batter_runs=batter_runs,
                            extras=extras_runs,
                            total_runs=total_runs,
                            extras_detail=extras or None,
                            wicket_detail=wicket_records or None,
                            data_status=data_status,
                            source_name=self.name,
                        )
                    )
                    if wicket_records:
                        self._save_partnership(
                            db, match, innings_number, partnership_number, partnership, data_status
                        )
                        partnership = None

            db.add(
                MatchInnings(
                    match_id=match.id,
                    innings_number=innings_number,
                    batting_team_id=team.id if team else None,
                    total_runs=innings_summary["runs"],
                    wickets=innings_summary["wickets"],
                    legal_balls=innings_summary["legal_balls"],
                    extras=innings_summary["extras"],
                    is_super_over=bool(innings.get("super_over", False)),
                    data_status=data_status,
                    source_name=self.name,
                )
            )

            if partnership:
                self._save_partnership(db, match, innings_number, partnership_number, partnership, data_status)

            for (bowler_id, _), over_stats in overs_bowling.items():
                if over_stats["legal"] == balls_per_over and over_stats["runs"] == 0:
                    bowling_stats[bowler_id]["maidens"] += 1

            dismissed_players = {
                item["player_id"]: item["dismissal"]
                for item in (
                    {"player_id": player_id, "dismissal": values["dismissal"]}
                    for player_id, values in batting_stats.items()
                    if values["dismissal"] and values["dismissal"] not in NOT_OUT_WICKETS
                )
            }
            for player_id, values in batting_stats.items():
                db.add(
                    BattingInnings(
                        match_id=match.id,
                        player_id=player_id,
                        innings_number=innings_number,
                        runs=values["runs"],
                        balls=values["balls"],
                        fours=values["fours"],
                        sixes=values["sixes"],
                        not_out=player_id not in dismissed_players,
                        dismissal=values["dismissal"],
                        data_status=data_status,
                        source_name=self.name,
                        source_url=CRICSHEET_BASE_URL,
                    )
                )
            for player_id, values in bowling_stats.items():
                legal_balls = values["balls"]
                db.add(
                    BowlingInnings(
                        match_id=match.id,
                        player_id=player_id,
                        innings_number=innings_number,
                        overs=legal_balls // 6 + (legal_balls % 6) / 10,
                        balls_bowled=legal_balls,
                        maidens=values["maidens"],
                        runs_conceded=values["runs"],
                        wickets=values["wickets"],
                        data_status=data_status,
                        source_name=self.name,
                        source_url=CRICSHEET_BASE_URL,
                    )
                )
            for player_id, values in fielding_stats.items():
                existing_fielding = db.query(FieldingPerformance).filter_by(
                    match_id=match.id,
                    player_id=player_id,
                ).first()
                if existing_fielding:
                    existing_fielding.catches += values["catches"]
                    existing_fielding.stumpings += values["stumpings"]
                    existing_fielding.run_outs += values["run_outs"]
                else:
                    db.add(
                        FieldingPerformance(
                            match_id=match.id,
                            player_id=player_id,
                            catches=values["catches"],
                            stumpings=values["stumpings"],
                            run_outs=values["run_outs"],
                            data_status=data_status,
                            source_name=self.name,
                        )
                    )

    @staticmethod
    def _add_fielders(fielding_stats, wicket, player_map):
        kind = str(wicket.get("kind", "")).lower()
        for fielder in wicket.get("fielders", []):
            name = fielder if isinstance(fielder, str) else fielder.get("name")
            player = player_map.get(name)
            if not player:
                continue
            if kind in {"caught", "caught and bowled"}:
                fielding_stats[player.id]["catches"] += 1
            elif kind == "stumped":
                fielding_stats[player.id]["stumpings"] += 1
            elif kind == "run out":
                fielding_stats[player.id]["run_outs"] += 1

    @staticmethod
    def _player_for_name(db, name, player_map, people_ids, match):
        player = player_map.get(name)
        if player:
            return player
        player = _get_or_create_player(
            db,
            name,
            match.gender,
            people_ids.get(name),
            source_name="cricsheet",
            incomplete=match.data_status == DataVerificationStatus.INCOMPLETE.value,
        )
        player_map[name] = player
        return player

    @staticmethod
    def _save_partnership(db, match, innings_number, partnership_number, values, data_status):
        if partnership_number < 1:
            return
        player_a_id, player_b_id = values["pair"]
        db.add(
            Partnership(
                match_id=match.id,
                innings_number=innings_number,
                partnership_number=partnership_number,
                player_a_id=player_a_id,
                player_b_id=player_b_id,
                runs=values["runs"],
                balls=values["balls"],
                wickets=values["wickets"],
                data_status=data_status,
                source_name="cricsheet",
            )
        )
