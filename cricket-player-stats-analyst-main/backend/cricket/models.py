from __future__ import annotations

from datetime import date, datetime
from enum import Enum

from sqlalchemy import Boolean, Date, DateTime, Enum as SqlEnum, ForeignKey, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from backend.core.database import Base


class Gender(str, Enum):
    MEN = "men"
    WOMEN = "women"
    MIXED = "mixed"
    UNKNOWN = "unknown"


def _enum_values(enum_class):
    return [member.value for member in enum_class]


class MatchStatus(str, Enum):
    SCHEDULED = "scheduled"
    LIVE = "live"
    COMPLETED = "completed"
    ABANDONED = "abandoned"
    CANCELLED = "cancelled"


class PlayerStatus(str, Enum):
    ACTIVE = "active"
    RETIRED = "retired"
    UNKNOWN = "unknown"


class PlayingRole(str, Enum):
    BATTER = "batter"
    BOWLER = "bowler"
    ALL_ROUNDER = "all_rounder"
    WICKET_KEEPER = "wicket_keeper"
    WICKET_KEEPER_BATTER = "wicket_keeper_batter"
    UNKNOWN = "unknown"


class TeamType(str, Enum):
    INTERNATIONAL = "international"
    DOMESTIC = "domestic"
    FRANCHISE = "franchise"
    CLUB = "club"
    OTHER = "other"


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200), index=True)
    short_name: Mapped[str] = mapped_column(String(100), nullable=True)
    gender: Mapped[Gender] = mapped_column(
        SqlEnum(Gender, name="gender", values_callable=_enum_values),
        default=Gender.UNKNOWN,
    )
    country_code: Mapped[str] = mapped_column(String(3), nullable=True, index=True)
    external_id: Mapped[str] = mapped_column(String(255), nullable=True, unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    team_memberships: Mapped[list[TeamMembership]] = relationship(back_populates="player")
    match_entries: Mapped[list[MatchPlayer]] = relationship(back_populates="player")
    profile: Mapped[PlayerProfile] = relationship(back_populates="player", uselist=False)


class Team(Base):
    __tablename__ = "teams"
    __table_args__ = (UniqueConstraint("name", "gender", name="uq_team_name_gender"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    short_name: Mapped[str] = mapped_column(String(50), nullable=True)
    country_code: Mapped[str] = mapped_column(String(3), nullable=True, index=True)
    gender: Mapped[Gender] = mapped_column(
        SqlEnum(Gender, name="gender", values_callable=_enum_values),
        default=Gender.UNKNOWN,
    )
    team_type: Mapped[TeamType] = mapped_column(
        SqlEnum(TeamType, name="team_type", values_callable=_enum_values),
        default=TeamType.OTHER,
    )
    external_id: Mapped[str] = mapped_column(String(255), nullable=True, unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    player_memberships: Mapped[list[TeamMembership]] = relationship(back_populates="team")


class TeamMembership(Base):
    __tablename__ = "team_memberships"
    __table_args__ = (UniqueConstraint("team_id", "player_id", name="uq_team_player"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"))
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"))
    start_date: Mapped[date] = mapped_column(Date, nullable=True)
    end_date: Mapped[date] = mapped_column(Date, nullable=True)

    team: Mapped[Team] = relationship(back_populates="player_memberships")
    player: Mapped[Player] = relationship(back_populates="team_memberships")


TeamPlayer = TeamMembership


class Format(Base):
    __tablename__ = "formats"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    competitions: Mapped[list[Competition]] = relationship(back_populates="format")
    matches: Mapped[list[Match]] = relationship(back_populates="format")


class Competition(Base):
    __tablename__ = "competitions"
    __table_args__ = (UniqueConstraint("name", "gender", name="uq_competition_name_gender"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    format_id: Mapped[int] = mapped_column(ForeignKey("formats.id", ondelete="SET NULL"), nullable=True)
    gender: Mapped[Gender] = mapped_column(
        SqlEnum(Gender, name="gender", values_callable=_enum_values),
        default=Gender.UNKNOWN,
    )
    description: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    format: Mapped[Format] = relationship(back_populates="competitions")
    seasons: Mapped[list[Season]] = relationship(back_populates="competition")
    matches: Mapped[list[Match]] = relationship(back_populates="competition")


class Season(Base):
    __tablename__ = "seasons"
    __table_args__ = (UniqueConstraint("competition_id", "name", name="uq_season_competition_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    competition_id: Mapped[int] = mapped_column(ForeignKey("competitions.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100))
    start_date: Mapped[date] = mapped_column(Date, nullable=True)
    end_date: Mapped[date] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    competition: Mapped[Competition] = relationship(back_populates="seasons")
    matches: Mapped[list[Match]] = relationship(back_populates="season")


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(primary_key=True)
    competition_id: Mapped[int] = mapped_column(ForeignKey("competitions.id", ondelete="SET NULL"), nullable=True)
    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.id", ondelete="SET NULL"), nullable=True)
    format_id: Mapped[int] = mapped_column(ForeignKey("formats.id", ondelete="SET NULL"), nullable=True)
    venue_id: Mapped[int] = mapped_column(ForeignKey("venues.id", ondelete="SET NULL"), nullable=True)
    external_id: Mapped[str] = mapped_column(String(255), nullable=True, unique=True, index=True)
    home_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="SET NULL"), nullable=True)
    away_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="SET NULL"), nullable=True)
    match_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    venue_name: Mapped[str] = mapped_column("venue", String(200), nullable=True)
    status: Mapped[MatchStatus] = mapped_column(
        SqlEnum(MatchStatus, name="match_status", values_callable=_enum_values),
        default=MatchStatus.SCHEDULED,
    )
    gender: Mapped[Gender] = mapped_column(
        SqlEnum(Gender, name="gender", values_callable=_enum_values),
        default=Gender.UNKNOWN,
    )
    result: Mapped[str] = mapped_column(String(100), nullable=True)
    outcome_details: Mapped[dict] = mapped_column(JSON, nullable=True)
    winner_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="SET NULL"), nullable=True)
    player_of_match_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="SET NULL"), nullable=True)
    source_name: Mapped[str] = mapped_column(String(200), nullable=True)
    source_url: Mapped[str] = mapped_column(String(1000), nullable=True)
    source_revision: Mapped[int] = mapped_column(nullable=True)
    data_status: Mapped[str] = mapped_column(String(32), default="unverified")
    data_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    competition: Mapped[Competition] = relationship(back_populates="matches")
    season: Mapped[Season] = relationship(back_populates="matches")
    format: Mapped[Format] = relationship(back_populates="matches")
    venue_entity: Mapped[Venue] = relationship(back_populates="matches")
    player_entries: Mapped[list[MatchPlayer]] = relationship(back_populates="match")

    @property
    def venue(self) -> str | None:
        return self.venue_name

    @venue.setter
    def venue(self, value: str | None) -> None:
        self.venue_name = value


class MatchPlayer(Base):
    __tablename__ = "match_players"
    __table_args__ = (UniqueConstraint("match_id", "team_id", "player_id", name="uq_match_team_player"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"))
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"))
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String(50), nullable=True)

    match: Mapped[Match] = relationship(back_populates="player_entries")
    player: Mapped[Player] = relationship(back_populates="match_entries")
    team: Mapped[Team] = relationship()
