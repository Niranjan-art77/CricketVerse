from sqlalchemy.orm import Session

from backend.cricket import models
from backend.cricket.intelligence_models import (
    Country,
    DataVerificationStatus,
    PlayerCareerStatistics,
    PlayerProfile,
    StatisticsScope,
    Venue,
)


def test_player_profile_statistics_and_constraints(db_session: Session):
    country = Country(name="India", iso_code="IND")
    venue = Venue(name="Test Venue", country=country)
    player = models.Player(full_name="Profile Player", gender=models.Gender.MEN)
    profile = PlayerProfile(
        player=player,
        country=country,
        playing_role=models.PlayingRole.BATTER,
        status=models.PlayerStatus.ACTIVE,
    )
    cricket_format = models.Format(code="T20I", name="T20 International")
    stats = PlayerCareerStatistics(
        player=player,
        scope=StatisticsScope.CAREER,
        runs=250,
        batting_average=25.0,
        centuries=1,
        wickets=0,
        data_status=DataVerificationStatus.VERIFIED,
    )

    db_session.add_all([country, venue, player, profile, cricket_format, stats])
    db_session.commit()

    assert db_session.get(PlayerProfile, profile.id).player.full_name == "Profile Player"
    assert db_session.get(Venue, venue.id).country.iso_code == "IND"
    assert db_session.get(PlayerCareerStatistics, stats.id).runs == 250


def test_duplicate_player_identity_is_rejected_by_unique_external_id(db_session: Session):
    first = models.Player(full_name="Identity A", external_id="source-person-1")
    second = models.Player(full_name="Identity B", external_id="source-person-1")
    db_session.add(first)
    db_session.commit()

    db_session.add(second)
    try:
        db_session.commit()
        raised = False
    except Exception:
        db_session.rollback()
        raised = True

    assert raised
