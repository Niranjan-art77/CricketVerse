from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.cricket.intelligence_models import PlayerProfile
from backend.cricket.models import Gender, Player, PlayerStatus, PlayingRole


def test_player_list_and_search_filter_batting_and_bowling_style(
    client: TestClient,
    db_session: Session,
):
    matching = Player(
        full_name="Test Batter",
        gender=Gender.WOMEN,
        country_code="IND",
        profile=PlayerProfile(
            playing_role=PlayingRole.BATTER,
            status=PlayerStatus.ACTIVE,
            batting_style="Left hand bat",
            bowling_style="Right arm medium",
        ),
    )
    other = Player(
        full_name="Test Bowler",
        gender=Gender.MEN,
        country_code="AUS",
        profile=PlayerProfile(
            playing_role=PlayingRole.BOWLER,
            status=PlayerStatus.RETIRED,
            batting_style="Right hand bat",
            bowling_style="Left arm orthodox",
        ),
    )
    db_session.add_all([matching, other])
    db_session.commit()

    listed = client.get(
        "/api/v1/players",
        params={"batting_style": "left hand", "bowling_style": "medium"},
    )
    searched = client.get(
        "/api/v1/players/search",
        params={
            "q": "Test",
            "batting_style": "left hand",
            "bowling_style": "medium",
            "gender": "women",
        },
    )

    assert listed.status_code == 200
    assert [row["full_name"] for row in listed.json()] == ["Test Batter"]
    assert searched.status_code == 200
    assert [row["full_name"] for row in searched.json()] == ["Test Batter"]


def test_cors_allows_configured_local_frontend_origin(client: TestClient):
    response = client.get(
        "/api/v1/health",
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_does_not_allow_unconfigured_origin(client: TestClient):
    response = client.get(
        "/api/v1/health",
        headers={"Origin": "https://untrusted.example"},
    )

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers
