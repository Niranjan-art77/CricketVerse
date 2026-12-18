from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.cricket import models
from backend.cricket.intelligence_models import (
    DataVerificationStatus,
    PlayerCareerStatistics,
    PlayerProfile,
    StatisticsScope,
)


def test_player_search_filters_statistics_and_pagination(client: TestClient, db_session: Session):
    cricket_format = models.Format(code="ODI", name="One Day International")
    player_a = models.Player(full_name="Verified Batter", gender=models.Gender.WOMEN, country_code="IND")
    player_b = models.Player(full_name="Other Batter", gender=models.Gender.MEN, country_code="AUS")
    db_session.add_all([cricket_format, player_a, player_b])
    db_session.flush()

    db_session.add_all(
        [
            PlayerProfile(player=player_a, playing_role=models.PlayingRole.BATTER),
            PlayerCareerStatistics(
                player=player_a,
                scope=StatisticsScope.CAREER,
                format_id=cricket_format.id,
                runs=1000,
                centuries=2,
                data_status=DataVerificationStatus.VERIFIED,
            ),
        ]
    )
    db_session.commit()

    search = client.get("/api/v1/players/search?q=Verified&country=IND&gender=women&role=batter")
    assert search.status_code == 200
    assert [item["full_name"] for item in search.json()] == ["Verified Batter"]

    paged = client.get("/api/v1/players?limit=1&offset=0&sort_by=full_name&sort_order=asc")
    assert paged.status_code == 200
    assert len(paged.json()) == 1

    statistics = client.get(f"/api/v1/players/{player_a.id}/statistics")
    assert statistics.status_code == 200
    assert statistics.json()[0]["runs"] == 1000


def test_records_leaderboard_uses_stored_statistics(client: TestClient, db_session: Session):
    cricket_format = models.Format(code="T20I", name="Twenty20 International")
    player = models.Player(full_name="Stored Stats Player", gender=models.Gender.MEN)
    db_session.add_all([cricket_format, player])
    db_session.flush()
    db_session.add(
        PlayerCareerStatistics(
            player=player,
            scope=StatisticsScope.CAREER,
            format_id=cricket_format.id,
            runs=777,
            data_status=DataVerificationStatus.VERIFIED,
            source_name="Verified provider",
        )
    )
    db_session.commit()

    response = client.get("/api/v1/records/leaderboards?metric=highest_run_scorers&format=T20I&limit=10")

    assert response.status_code == 200
    assert response.json()[0]["player_id"] == player.id
    assert response.json()[0]["value"] == 777
