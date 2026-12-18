from sqlalchemy.orm import Session

from backend.cricket.models import Competition, Format, Gender, Match, MatchStatus, Player, Season, Team


def test_initial_cricket_models_create_and_link(db_session: Session):
    player = Player(full_name="Test Player", gender=Gender.MIXED)
    team = Team(name="Test Team", gender=Gender.MIXED)
    cricket_format = Format(code="TEST", name="Test Format")
    competition = Competition(name="Test Competition", format=cricket_format, gender=Gender.MIXED)
    season = Season(name="2026", competition=competition)
    db_session.add_all([player, team, competition, season])
    db_session.flush()
    match = Match(
        competition=competition,
        season=season,
        format=cricket_format,
        home_team_id=team.id,
        status=MatchStatus.SCHEDULED,
    )

    db_session.add(match)
    db_session.commit()

    assert db_session.get(Player, player.id).full_name == "Test Player"
    assert db_session.get(Team, team.id).name == "Test Team"
    assert db_session.get(Format, cricket_format.id).code == "TEST"
    assert db_session.get(Competition, competition.id).name == "Test Competition"
    assert db_session.get(Season, season.id).name == "2026"
    assert db_session.get(Match, match.id).status == MatchStatus.SCHEDULED
