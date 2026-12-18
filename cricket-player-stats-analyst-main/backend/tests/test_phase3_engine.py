from copy import deepcopy
import json
import zipfile
from io import BytesIO

import pytest
import httpx
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.cricket import models
from backend.cricket.intelligence_models import (
    BattingInnings,
    BowlingInnings,
    DataVerificationStatus,
    DeliveryEvent,
    FieldingPerformance,
    ImportBatch,
    MatchInnings,
    PlayerCareerStatistics,
    PlayerSourceIdentity,
    StatisticsScope,
    Venue,
)
from backend.cricket.sources.cricsheet import CricsheetSource
from backend.cricket.sources.sportmonks import SportMonksClient
from backend.cricket.import_service import import_player_records


TEST_MATCH = {
    "meta": {"data_version": "1.3.0", "created": "2024-01-03T00:00:00Z", "revision": 1},
    "info": {
        "balls_per_over": 6,
        "dates": ["2024-01-02"],
        "event": {"name": "Test-only Series"},
        "gender": "female",
        "match_type": "T20",
        "outcome": {"winner": "Alpha"},
        "players": {"Alpha": ["Player A"], "Beta": ["Player B"]},
        "registry": {
            "people": {"Player A": "person-a", "Player B": "person-b"},
            "venues": {"Test Ground": "venue-test"},
        },
        "season": "2024",
        "team_type": "club",
        "teams": ["Alpha", "Beta"],
        "venue": "Test Ground",
    },
    "innings": [
        {
            "team": "Alpha",
            "overs": [
                {
                    "over": 0,
                    "deliveries": [
                        {
                            "batter": "Player A",
                            "bowler": "Player B",
                            "non_striker": "Player A",
                            "runs": {"batter": 4, "extras": 0, "total": 4},
                        },
                        {
                            "batter": "Player A",
                            "bowler": "Player B",
                            "non_striker": "Player A",
                            "extras": {"wides": 1},
                            "runs": {"batter": 0, "extras": 1, "total": 1},
                        },
                        {
                            "batter": "Player A",
                            "bowler": "Player B",
                            "non_striker": "Player A",
                            "extras": {"noballs": 1},
                            "runs": {"batter": 1, "extras": 1, "total": 2},
                        },
                        {
                            "batter": "Player A",
                            "bowler": "Player B",
                            "non_striker": "Player A",
                            "runs": {"batter": 0, "extras": 0, "total": 0},
                            "wickets": [
                                {
                                    "kind": "caught",
                                    "player_out": "Player A",
                                    "fielders": [{"name": "Player B"}],
                                }
                            ],
                        },
                    ],
                }
            ],
        }
    ],
}


def _cricsheet_zip(payload: dict = TEST_MATCH) -> BytesIO:
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("match-test.json", json.dumps(payload))
    buffer.seek(0)
    return buffer


def test_cricsheet_ingestion_and_reimport_are_idempotent(db_session: Session):
    source = CricsheetSource()
    batch = source.ingest(db_session, _cricsheet_zip(), filename="test-fixture.zip")

    assert batch.rows_accepted == 1
    assert batch.rows_rejected == 0
    assert db_session.query(models.Match).count() == 1
    assert db_session.query(DeliveryEvent).count() == 4
    innings_summary = db_session.query(MatchInnings).one()
    assert innings_summary.total_runs == 7
    assert innings_summary.wickets == 1
    assert innings_summary.legal_balls == 2
    assert innings_summary.extras == 2
    assert db_session.query(PlayerSourceIdentity).count() == 2
    assert db_session.query(Venue).one().matches[0].venue == "Test Ground"

    batter = db_session.query(models.Player).filter_by(full_name="Player A").one()
    bowler = db_session.query(models.Player).filter_by(full_name="Player B").one()
    batting = db_session.query(BattingInnings).filter_by(player_id=batter.id).one()
    bowling = db_session.query(BowlingInnings).filter_by(player_id=bowler.id).one()
    fielding = db_session.query(FieldingPerformance).filter_by(player_id=bowler.id).one()
    stats = db_session.query(PlayerCareerStatistics).filter_by(
        player_id=batter.id,
        scope=StatisticsScope.CAREER,
    ).one()
    competition_stats = db_session.query(PlayerCareerStatistics).filter_by(
        player_id=batter.id,
        scope=StatisticsScope.COMPETITION,
    ).one()
    season_stats = db_session.query(PlayerCareerStatistics).filter_by(
        player_id=batter.id,
        scope=StatisticsScope.SEASON,
    ).one()

    assert batting.runs == 5
    assert batting.balls == 3
    assert not batting.not_out
    assert bowling.balls_bowled == 2
    assert bowling.runs_conceded == 7
    assert bowling.wickets == 1
    assert fielding.catches == 1
    assert stats.runs == 5
    assert stats.data_status == DataVerificationStatus.VERIFIED
    assert competition_stats.runs == 5
    assert season_stats.runs == 5
    assert db_session.query(models.Match).one().format.code == "T20"

    repeated = source.ingest(db_session, _cricsheet_zip(), filename="test-fixture.zip")
    assert repeated.id == batch.id
    assert db_session.query(models.Match).count() == 1
    assert db_session.query(ImportBatch).count() == 1


def test_cricsheet_rejects_bad_match_without_partial_rows(db_session: Session):
    payload = {"info": {"teams": ["Alpha"]}}
    batch = CricsheetSource().ingest(db_session, _cricsheet_zip(payload), filename="bad.zip")

    assert batch.rows_rejected == 1
    assert batch.rows_accepted == 0
    assert batch.data_status == DataVerificationStatus.INCOMPLETE
    assert db_session.query(models.Team).count() == 0
    assert db_session.query(models.Match).count() == 0
    assert batch.errors[0].code == "invalid_cricsheet_match"


def test_retired_hurt_is_not_counted_as_a_dismissal(db_session: Session):
    payload = deepcopy(TEST_MATCH)
    payload["innings"][0]["overs"][0]["deliveries"] = [
        {
            "batter": "Player A",
            "bowler": "Player B",
            "non_striker": "Player A",
            "runs": {"batter": 0, "extras": 0, "total": 0},
            "wickets": [
                {"kind": "retired hurt", "player_out": "Player A"}
            ],
        }
    ]
    CricsheetSource().ingest(
        db_session,
        _cricsheet_zip(payload),
        filename="retired-hurt.zip",
    )

    batting = db_session.query(BattingInnings).one()
    innings = db_session.query(MatchInnings).one()
    assert batting.not_out is True
    assert batting.dismissal == "retired hurt"
    assert innings.wickets == 0


def test_delivery_position_unique_constraint(db_session: Session):
    match = models.Match()
    db_session.add(match)
    db_session.flush()
    delivery = DeliveryEvent(
        match_id=match.id,
        innings_number=1,
        over_number=0,
        delivery_number=1,
        data_status=DataVerificationStatus.UNVERIFIED,
    )
    db_session.add(delivery)
    db_session.commit()
    db_session.add(
        DeliveryEvent(
            match_id=match.id,
            innings_number=1,
            over_number=0,
            delivery_number=1,
            data_status=DataVerificationStatus.UNVERIFIED,
        )
    )

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_player_and_match_api_endpoints_use_stored_data(client, db_session: Session):
    player = models.Player(full_name="API Match Player", gender=models.Gender.MEN)
    match = models.Match(gender=models.Gender.MEN, venue="API Ground")
    db_session.add_all([player, match])
    db_session.commit()
    player_page = client.get("/api/v1/players", params={"limit": 1})
    assert player_page.status_code == 200
    assert player_page.json()[0]["full_name"] == "API Match Player"
    match_response = client.get(f"/api/v1/matches/{match.id}")
    assert match_response.status_code == 200
    assert match_response.json()["venue"] == "API Ground"
    assert client.get(f"/api/v1/matches/{match.id}/scorecard").json()["deliveries"] == []
    response = client.get("/api/v1/data-sources")
    assert response.status_code == 200
    assert {source["name"] for source in response.json()} >= {"cricsheet", "sportmonks", "ICC"}


def test_cricsheet_upload_api_records_a_test_fixture(client):
    response = client.post(
        "/api/v1/imports/cricsheet/upload",
        files={"file": ("test-fixture.zip", _cricsheet_zip(), "application/zip")},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["rows_accepted"] == 1
    status = client.get(f"/api/v1/imports/{result['id']}")
    assert status.status_code == 200
    assert status.json()["source_name"] == "cricsheet"
    player = client.get(
        "/api/v1/players/search",
        params={"q": "Player A"},
    ).json()[0]
    player_matches = client.get(f"/api/v1/players/{player['id']}/matches")
    assert player_matches.status_code == 200
    assert len(player_matches.json()) == 1
    match = client.get("/api/v1/matches", params={"limit": 1}).json()[0]
    scorecard = client.get(
        f"/api/v1/matches/{match['id']}/scorecard"
    )
    assert scorecard.status_code == 200
    assert scorecard.json()["innings"][0]["total_runs"] == 7


def test_team_roster_and_team_records_use_historical_match_appearances(client):
    source_response = client.post(
        "/api/v1/imports/cricsheet/upload",
        files={"file": ("team-fixture.zip", _cricsheet_zip(), "application/zip")},
    )
    assert source_response.status_code == 200
    team = client.get("/api/v1/teams", params={"limit": 1}).json()[0]

    roster = client.get(f"/api/v1/teams/{team['id']}/roster")
    assert roster.status_code == 200
    assert roster.json()["members"]
    assert roster.json()["members"][0]["source"] == "historical_match_appearance"

    records = client.get("/api/v1/records/team-innings")
    assert records.status_code == 200
    assert records.json()[0]["runs"] == 7


def test_sportmonks_client_requires_a_configured_secret():
    with pytest.raises(RuntimeError, match="CRICKETVERSE_SPORTMONKS_API_TOKEN"):
        SportMonksClient(api_token="").fetch("fixtures")


def test_sportmonks_client_fetches_documented_json_without_exposing_token(
    monkeypatch,
):
    request_data = {}

    class Response:
        status_code = 200

        @staticmethod
        def raise_for_status():
            return None

        @staticmethod
        def json():
            return {"data": {"id": 123}}

    def fake_get(url, *, params, timeout):
        request_data.update({"url": url, "params": params, "timeout": timeout})
        return Response()

    monkeypatch.setattr("backend.cricket.sources.sportmonks.httpx.get", fake_get)
    body = SportMonksClient(
        "test-token",
        base_url="https://api.example.test/v2",
    ).fetch_fixture(123)

    assert body == {"data": {"id": 123}}
    assert request_data["url"] == "https://api.example.test/v2/fixtures/123"
    assert request_data["params"]["api_token"] == "test-token"


def test_sportmonks_network_errors_do_not_leak_token(monkeypatch):
    request = httpx.Request(
        "GET",
        "https://api.example.test/fixtures?api_token=private-token",
    )
    sleeps = []

    def fail_get(*args, **kwargs):
        raise httpx.ConnectError("connection failed", request=request)

    monkeypatch.setattr("backend.cricket.sources.sportmonks.httpx.get", fail_get)
    monkeypatch.setattr("backend.cricket.sources.sportmonks.time.sleep", sleeps.append)
    with pytest.raises(RuntimeError) as error:
        SportMonksClient("private-token", base_url="https://api.example.test").fetch(
            "fixtures"
        )

    assert "private-token" not in str(error.value)
    assert error.value.__cause__ is None
    assert len(sleeps) == 2


def test_player_source_identity_is_idempotent_and_ambiguous_names_are_reported(
    db_session: Session,
):
    kwargs = {
        "name": "source player import",
        "source_name": "Provider A",
        "source_url": None,
        "file_format": "json",
        "data_status": "verified",
    }
    record = [{"full_name": "Same Name", "gender": "men", "external_id": "id-1"}]
    first = import_player_records(db_session, record, **kwargs)
    assert first.rows_accepted == 1
    assert db_session.query(PlayerSourceIdentity).count() == 1

    second = import_player_records(db_session, record, **kwargs)
    assert second.rows_accepted == 0
    assert second.duplicate_rows == 1

    other_source = import_player_records(
        db_session,
        record,
        **{**kwargs, "source_name": "Provider B"},
    )
    assert other_source.rows_accepted == 0
    assert other_source.rows_rejected == 1
    assert other_source.errors[0].code == "ambiguous_player_identity"
    assert db_session.query(models.Player).filter_by(full_name="Same Name").count() == 1
