from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Optional

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum as SqlEnum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from backend.core.database import Base
from backend.cricket.models import Gender, Match, MatchStatus, Player, PlayingRole, PlayerStatus, Team


def _enum_values(enum_class):
    return [member.value for member in enum_class]


class DataVerificationStatus(str, Enum):
    VERIFIED = "verified"
    INCOMPLETE = "incomplete"
    UNVERIFIED = "unverified"
    SYNTHETIC_DEMO = "synthetic_demo"


class StatisticsScope(str, Enum):
    CAREER = "career"
    FORMAT = "format"
    COMPETITION = "competition"
    SEASON = "season"
    TEAM = "team"


class ImportStatus(str, Enum):
    PENDING = "pending"
    VALIDATING = "validating"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    FAILED = "failed"


class Country(Base):
    __tablename__ = "countries"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    iso_code: Mapped[str] = mapped_column(String(3), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    venues: Mapped[list[Venue]] = relationship(back_populates="country")


class Venue(Base):
    __tablename__ = "venues"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    city: Mapped[str] = mapped_column(String(150), nullable=True)
    country_id: Mapped[int] = mapped_column(ForeignKey("countries.id", ondelete="SET NULL"), nullable=True)
    external_id: Mapped[str] = mapped_column(String(255), nullable=True, unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    country: Mapped[Country] = relationship(back_populates="venues")
    matches: Mapped[list[Match]] = relationship(back_populates="venue_entity")


class PlayerProfile(Base):
    __tablename__ = "player_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), unique=True)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=True)
    birth_place: Mapped[str] = mapped_column(String(200), nullable=True)
    country_id: Mapped[int] = mapped_column(ForeignKey("countries.id", ondelete="SET NULL"), nullable=True)
    playing_role: Mapped[PlayingRole] = mapped_column(
        SqlEnum(PlayingRole, name="playing_role", values_callable=_enum_values),
        default=PlayingRole.UNKNOWN,
    )
    status: Mapped[PlayerStatus] = mapped_column(
        SqlEnum(PlayerStatus, name="player_status", values_callable=_enum_values),
        default=PlayerStatus.UNKNOWN,
    )
    batting_style: Mapped[str] = mapped_column(String(100), nullable=True)
    bowling_style: Mapped[str] = mapped_column(String(100), nullable=True)
    biography: Mapped[str] = mapped_column(Text, nullable=True)
    profile_image_url: Mapped[str] = mapped_column(String(1000), nullable=True)
    career_debut_match_id: Mapped[int] = mapped_column(
        ForeignKey("matches.id", ondelete="SET NULL"), nullable=True
    )
    external_ids: Mapped[dict] = mapped_column(JSON, nullable=True, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    player: Mapped[Player] = relationship(back_populates="profile")
    country: Mapped[Country] = relationship()


class BattingInnings(Base):
    __tablename__ = "batting_innings"
    __table_args__ = (
        UniqueConstraint("match_id", "player_id", "innings_number", name="uq_batting_innings"),
        CheckConstraint("innings_number > 0", name="ck_batting_innings_positive_number"),
        CheckConstraint("runs >= 0", name="ck_batting_innings_nonnegative_runs"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), index=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), index=True)
    innings_number: Mapped[int] = mapped_column(Integer)
    runs: Mapped[int] = mapped_column(Integer, default=0)
    balls: Mapped[int] = mapped_column(Integer, nullable=True)
    fours: Mapped[int] = mapped_column(Integer, nullable=True)
    sixes: Mapped[int] = mapped_column(Integer, nullable=True)
    not_out: Mapped[bool] = mapped_column(Boolean, default=False)
    dismissal: Mapped[str] = mapped_column(String(100), nullable=True)
    data_status: Mapped[DataVerificationStatus] = mapped_column(
        SqlEnum(DataVerificationStatus, name="data_verification_status", values_callable=_enum_values),
        default=DataVerificationStatus.UNVERIFIED,
    )
    source_name: Mapped[str] = mapped_column(String(200), nullable=True)
    source_url: Mapped[str] = mapped_column(String(1000), nullable=True)

    match: Mapped[Match] = relationship()
    player: Mapped[Player] = relationship()


class BowlingInnings(Base):
    __tablename__ = "bowling_innings"
    __table_args__ = (
        UniqueConstraint("match_id", "player_id", "innings_number", name="uq_bowling_innings"),
        CheckConstraint("innings_number > 0", name="ck_bowling_innings_positive_number"),
        CheckConstraint("wickets >= 0", name="ck_bowling_innings_nonnegative_wickets"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), index=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), index=True)
    innings_number: Mapped[int] = mapped_column(Integer)
    overs: Mapped[float] = mapped_column(Float, nullable=True)
    balls_bowled: Mapped[int] = mapped_column(Integer, nullable=True)
    maidens: Mapped[int] = mapped_column(Integer, nullable=True)
    runs_conceded: Mapped[int] = mapped_column(Integer, nullable=True)
    wickets: Mapped[int] = mapped_column(Integer, default=0)
    data_status: Mapped[DataVerificationStatus] = mapped_column(
        SqlEnum(DataVerificationStatus, name="data_verification_status", values_callable=_enum_values),
        default=DataVerificationStatus.UNVERIFIED,
    )
    source_name: Mapped[str] = mapped_column(String(200), nullable=True)
    source_url: Mapped[str] = mapped_column(String(1000), nullable=True)

    match: Mapped[Match] = relationship()
    player: Mapped[Player] = relationship()


class FieldingPerformance(Base):
    __tablename__ = "fielding_performances"
    __table_args__ = (
        UniqueConstraint("match_id", "player_id", name="uq_fielding_performance"),
        CheckConstraint(
            "catches >= 0 AND stumpings >= 0 AND run_outs >= 0",
            name="ck_fielding_nonnegative_counts",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), index=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), index=True)
    catches: Mapped[int] = mapped_column(Integer, default=0)
    stumpings: Mapped[int] = mapped_column(Integer, default=0)
    run_outs: Mapped[int] = mapped_column(Integer, default=0)
    data_status: Mapped[DataVerificationStatus] = mapped_column(
        SqlEnum(DataVerificationStatus, name="data_verification_status", values_callable=_enum_values),
        default=DataVerificationStatus.UNVERIFIED,
    )
    source_name: Mapped[str] = mapped_column(String(200), nullable=True)

    match: Mapped[Match] = relationship()
    player: Mapped[Player] = relationship()


class MatchInnings(Base):
    __tablename__ = "match_innings"
    __table_args__ = (
        UniqueConstraint("match_id", "innings_number", name="uq_match_innings_number"),
        CheckConstraint(
            "innings_number > 0 AND total_runs >= 0 AND wickets >= 0 AND legal_balls >= 0",
            name="ck_match_innings_nonnegative",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), index=True)
    innings_number: Mapped[int] = mapped_column(Integer)
    batting_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="SET NULL"), nullable=True)
    total_runs: Mapped[int] = mapped_column(Integer, default=0)
    wickets: Mapped[int] = mapped_column(Integer, default=0)
    legal_balls: Mapped[int] = mapped_column(Integer, default=0)
    extras: Mapped[int] = mapped_column(Integer, default=0)
    is_super_over: Mapped[bool] = mapped_column(Boolean, default=False)
    data_status: Mapped[DataVerificationStatus] = mapped_column(
        SqlEnum(
            DataVerificationStatus,
            name="data_verification_status",
            values_callable=_enum_values,
        ),
        default=DataVerificationStatus.UNVERIFIED,
    )
    source_name: Mapped[str] = mapped_column(String(200), nullable=True)

    match: Mapped[Match] = relationship()
    batting_team: Mapped[Team] = relationship()


class PlayerCareerStatistics(Base):
    __tablename__ = "player_career_statistics"
    __table_args__ = (
        UniqueConstraint(
            "player_id",
            "scope",
            "format_id",
            "competition_id",
            "season_id",
            name="uq_player_statistics_scope",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), index=True)
    scope: Mapped[StatisticsScope] = mapped_column(
        SqlEnum(StatisticsScope, name="statistics_scope", values_callable=_enum_values),
        default=StatisticsScope.CAREER,
    )
    format_id: Mapped[int] = mapped_column(ForeignKey("formats.id", ondelete="SET NULL"), nullable=True, index=True)
    competition_id: Mapped[int] = mapped_column(ForeignKey("competitions.id", ondelete="SET NULL"), nullable=True)
    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.id", ondelete="SET NULL"), nullable=True)

    batting_matches: Mapped[int] = mapped_column(Integer, nullable=True)
    batting_innings: Mapped[int] = mapped_column(Integer, nullable=True)
    runs: Mapped[int] = mapped_column(Integer, nullable=True)
    highest_score: Mapped[int] = mapped_column(Integer, nullable=True)
    batting_average: Mapped[float] = mapped_column(Float, nullable=True)
    batting_strike_rate: Mapped[float] = mapped_column(Float, nullable=True)
    centuries: Mapped[int] = mapped_column(Integer, nullable=True)
    half_centuries: Mapped[int] = mapped_column(Integer, nullable=True)
    fours: Mapped[int] = mapped_column(Integer, nullable=True)
    sixes: Mapped[int] = mapped_column(Integer, nullable=True)
    not_outs: Mapped[int] = mapped_column(Integer, nullable=True)

    bowling_matches: Mapped[int] = mapped_column(Integer, nullable=True)
    bowling_innings: Mapped[int] = mapped_column(Integer, nullable=True)
    overs: Mapped[float] = mapped_column(Float, nullable=True)
    maidens: Mapped[int] = mapped_column(Integer, nullable=True)
    runs_conceded: Mapped[int] = mapped_column(Integer, nullable=True)
    wickets: Mapped[int] = mapped_column(Integer, nullable=True)
    bowling_average: Mapped[float] = mapped_column(Float, nullable=True)
    economy: Mapped[float] = mapped_column(Float, nullable=True)
    bowling_strike_rate: Mapped[float] = mapped_column(Float, nullable=True)
    best_bowling_overs: Mapped[float] = mapped_column(Float, nullable=True)
    best_bowling_wickets: Mapped[int] = mapped_column(Integer, nullable=True)
    best_bowling_runs: Mapped[int] = mapped_column(Integer, nullable=True)
    five_wicket_hauls: Mapped[int] = mapped_column(Integer, nullable=True)

    catches: Mapped[int] = mapped_column(Integer, nullable=True)
    stumpings: Mapped[int] = mapped_column(Integer, nullable=True)
    run_outs: Mapped[int] = mapped_column(Integer, nullable=True)

    data_status: Mapped[DataVerificationStatus] = mapped_column(
        SqlEnum(DataVerificationStatus, name="data_verification_status", values_callable=_enum_values),
        default=DataVerificationStatus.UNVERIFIED,
    )
    source_name: Mapped[str] = mapped_column(String(200), nullable=True)
    source_url: Mapped[str] = mapped_column(String(1000), nullable=True)
    last_verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    player: Mapped[Player] = relationship()


class PlayerMilestone(Base):
    __tablename__ = "player_milestones"
    __table_args__ = (
        UniqueConstraint("player_id", "milestone_type", "record_value", "achieved_on", name="uq_player_milestone"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), index=True)
    format_id: Mapped[int] = mapped_column(ForeignKey("formats.id", ondelete="SET NULL"), nullable=True)
    milestone_type: Mapped[str] = mapped_column(String(100), index=True)
    record_value: Mapped[str] = mapped_column(String(100))
    achieved_on: Mapped[date] = mapped_column(Date, nullable=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="SET NULL"), nullable=True)
    data_status: Mapped[DataVerificationStatus] = mapped_column(
        SqlEnum(DataVerificationStatus, name="data_verification_status", values_callable=_enum_values),
        default=DataVerificationStatus.UNVERIFIED,
    )
    source_name: Mapped[str] = mapped_column(String(200), nullable=True)
    source_url: Mapped[str] = mapped_column(String(1000), nullable=True)
    details: Mapped[str] = mapped_column(JSON, nullable=True)

    player: Mapped[Player] = relationship()


class ImportBatch(Base):
    __tablename__ = "import_batches"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    source_name: Mapped[str] = mapped_column(String(200))
    source_url: Mapped[str] = mapped_column(String(1000), nullable=True)
    file_format: Mapped[str] = mapped_column(String(20))
    status: Mapped[ImportStatus] = mapped_column(
        SqlEnum(ImportStatus, name="import_status", values_callable=_enum_values),
        default=ImportStatus.PENDING,
    )
    data_status: Mapped[DataVerificationStatus] = mapped_column(
        SqlEnum(DataVerificationStatus, name="data_verification_status", values_callable=_enum_values),
        default=DataVerificationStatus.UNVERIFIED,
    )
    rows_total: Mapped[int] = mapped_column(Integer, default=0)
    rows_accepted: Mapped[int] = mapped_column(Integer, default=0)
    rows_rejected: Mapped[int] = mapped_column(Integer, default=0)
    duplicate_rows: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    summary: Mapped[dict] = mapped_column(JSON, nullable=True)
    dataset_key: Mapped[str] = mapped_column(String(500), nullable=True, unique=True, index=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str] = mapped_column(Text, nullable=True)
    freshness_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    errors: Mapped[list[ImportError]] = relationship(back_populates="batch")


class ImportError(Base):
    __tablename__ = "import_errors"

    id: Mapped[int] = mapped_column(primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("import_batches.id", ondelete="CASCADE"), index=True)
    row_number: Mapped[int] = mapped_column(Integer, nullable=True)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=True)
    code: Mapped[str] = mapped_column(String(100))
    message: Mapped[str] = mapped_column(String(1000))
    raw_record: Mapped[dict] = mapped_column(JSON, nullable=True)

    batch: Mapped[ImportBatch] = relationship(back_populates="errors")


class PlayerSourceIdentity(Base):
    __tablename__ = "player_source_identities"
    __table_args__ = (
        UniqueConstraint("source_name", "source_id", name="uq_player_source_identity"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), index=True)
    source_name: Mapped[str] = mapped_column(String(200))
    source_id: Mapped[str] = mapped_column(String(255))
    source_url: Mapped[str] = mapped_column(String(1000), nullable=True)
    display_name: Mapped[str] = mapped_column(String(200), nullable=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    player: Mapped[Player] = relationship()


class DeliveryEvent(Base):
    __tablename__ = "delivery_events"
    __table_args__ = (
        UniqueConstraint(
            "match_id",
            "innings_number",
            "over_number",
            "delivery_number",
            name="uq_delivery_match_position",
        ),
        CheckConstraint("innings_number > 0", name="ck_delivery_positive_innings"),
        CheckConstraint("over_number >= 0 AND delivery_number > 0", name="ck_delivery_positive_position"),
        CheckConstraint(
            "batter_runs >= 0 AND total_runs >= 0",
            name="ck_delivery_nonnegative_runs",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), index=True)
    innings_number: Mapped[int] = mapped_column(Integer)
    batting_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="SET NULL"), nullable=True)
    over_number: Mapped[int] = mapped_column(Integer)
    delivery_number: Mapped[int] = mapped_column(Integer)
    batter_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="SET NULL"), nullable=True)
    bowler_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="SET NULL"), nullable=True)
    non_striker_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="SET NULL"), nullable=True)
    batter_runs: Mapped[int] = mapped_column(Integer, default=0, server_default=text("0"))
    extras: Mapped[int] = mapped_column(Integer, default=0, server_default=text("0"))
    total_runs: Mapped[int] = mapped_column(Integer, default=0, server_default=text("0"))
    extras_detail: Mapped[dict] = mapped_column(JSON, nullable=True)
    wicket_detail: Mapped[dict] = mapped_column(JSON, nullable=True)
    data_status: Mapped[DataVerificationStatus] = mapped_column(
        SqlEnum(
            DataVerificationStatus,
            name="data_verification_status",
            values_callable=_enum_values,
        ),
        default=DataVerificationStatus.UNVERIFIED,
    )
    source_name: Mapped[str] = mapped_column(String(200), nullable=True)


class Partnership(Base):
    __tablename__ = "partnerships"
    __table_args__ = (
        UniqueConstraint("match_id", "innings_number", "partnership_number", name="uq_match_partnership"),
        CheckConstraint("partnership_number > 0 AND runs >= 0", name="ck_partnership_nonnegative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), index=True)
    innings_number: Mapped[int] = mapped_column(Integer)
    partnership_number: Mapped[int] = mapped_column(Integer)
    player_a_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="SET NULL"), nullable=True)
    player_b_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="SET NULL"), nullable=True)
    runs: Mapped[int] = mapped_column(Integer, default=0, server_default=text("0"))
    balls: Mapped[int] = mapped_column(Integer, nullable=True)
    wickets: Mapped[int] = mapped_column(Integer, default=0, server_default=text("0"))
    data_status: Mapped[DataVerificationStatus] = mapped_column(
        SqlEnum(
            DataVerificationStatus,
            name="data_verification_status",
            values_callable=_enum_values,
        ),
        default=DataVerificationStatus.UNVERIFIED,
    )
    source_name: Mapped[str] = mapped_column(String(200), nullable=True)
