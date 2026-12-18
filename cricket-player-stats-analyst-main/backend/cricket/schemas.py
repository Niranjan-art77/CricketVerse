from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from backend.cricket.models import Gender, MatchStatus, PlayingRole, PlayerStatus, TeamType
from backend.cricket.intelligence_models import (
    DataVerificationStatus,
    ImportStatus,
    StatisticsScope,
)


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PlayerCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    short_name: Optional[str] = Field(default=None, max_length=100)
    gender: Gender = Gender.UNKNOWN
    country_code: Optional[str] = Field(default=None, min_length=3, max_length=3)


class PlayerRead(ORMModel):
    id: int
    full_name: str
    short_name: Optional[str]
    gender: Gender
    country_code: Optional[str]
    created_at: datetime
    updated_at: datetime


class TeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    short_name: Optional[str] = Field(default=None, max_length=50)
    country_code: Optional[str] = Field(default=None, min_length=3, max_length=3)
    gender: Gender = Gender.UNKNOWN
    team_type: TeamType = TeamType.OTHER
    external_id: Optional[str] = Field(default=None, max_length=255)


class TeamRead(ORMModel):
    id: int
    name: str
    short_name: Optional[str]
    country_code: Optional[str]
    gender: Gender
    team_type: TeamType
    external_id: Optional[str]
    created_at: datetime
    updated_at: datetime


class FormatCreate(BaseModel):
    code: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None


class FormatRead(ORMModel):
    id: int
    code: str
    name: str
    description: Optional[str]
    created_at: datetime


class CompetitionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    format_id: Optional[int] = None
    gender: Gender = Gender.UNKNOWN
    description: Optional[str] = None


class CompetitionRead(ORMModel):
    id: int
    name: str
    format_id: Optional[int]
    gender: Gender
    description: Optional[str]
    created_at: datetime
    updated_at: datetime


class SeasonCreate(BaseModel):
    competition_id: int
    name: str = Field(min_length=1, max_length=100)
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class SeasonRead(ORMModel):
    id: int
    competition_id: int
    name: str
    start_date: Optional[date]
    end_date: Optional[date]
    created_at: datetime


class MatchCreate(BaseModel):
    competition_id: Optional[int] = None
    season_id: Optional[int] = None
    format_id: Optional[int] = None
    venue_id: Optional[int] = None
    external_id: Optional[str] = Field(default=None, max_length=255)
    home_team_id: Optional[int] = None
    away_team_id: Optional[int] = None
    match_date: Optional[datetime] = None
    venue: Optional[str] = Field(default=None, max_length=200)
    status: MatchStatus = MatchStatus.SCHEDULED
    gender: Gender = Gender.UNKNOWN
    result: Optional[str] = Field(default=None, max_length=100)
    source_name: Optional[str] = Field(default=None, max_length=200)
    source_url: Optional[str] = Field(default=None, max_length=1000)


class MatchRead(ORMModel):
    id: int
    competition_id: Optional[int]
    season_id: Optional[int]
    format_id: Optional[int]
    venue_id: Optional[int]
    external_id: Optional[str]
    home_team_id: Optional[int]
    away_team_id: Optional[int]
    match_date: Optional[datetime]
    venue: Optional[str]
    status: MatchStatus
    gender: Gender
    result: Optional[str]
    source_name: Optional[str]
    source_url: Optional[str]
    data_status: Optional[str]
    created_at: datetime
    updated_at: datetime


class MatchDetailRead(MatchRead):
    outcome_details: Optional[dict]
    winner_team_id: Optional[int]
    player_of_match_id: Optional[int]
    source_revision: Optional[int]
    data_updated_at: Optional[datetime]


class MatchInningsRead(ORMModel):
    id: int
    match_id: int
    innings_number: int
    batting_team_id: Optional[int]
    total_runs: int
    wickets: int
    legal_balls: int
    extras: int
    is_super_over: bool
    data_status: DataVerificationStatus
    source_name: Optional[str]


class BattingInningsRead(ORMModel):
    id: int
    match_id: int
    player_id: int
    innings_number: int
    runs: int
    balls: Optional[int]
    fours: Optional[int]
    sixes: Optional[int]
    not_out: bool
    dismissal: Optional[str]
    data_status: DataVerificationStatus
    source_name: Optional[str]
    source_url: Optional[str]


class BowlingInningsRead(ORMModel):
    id: int
    match_id: int
    player_id: int
    innings_number: int
    overs: Optional[float]
    balls_bowled: Optional[int]
    maidens: Optional[int]
    runs_conceded: Optional[int]
    wickets: int
    data_status: DataVerificationStatus
    source_name: Optional[str]
    source_url: Optional[str]


class FieldingPerformanceRead(ORMModel):
    id: int
    match_id: int
    player_id: int
    catches: int
    stumpings: int
    run_outs: int
    data_status: DataVerificationStatus
    source_name: Optional[str]


class DeliveryEventRead(ORMModel):
    id: int
    match_id: int
    innings_number: int
    batting_team_id: Optional[int]
    over_number: int
    delivery_number: int
    batter_id: Optional[int]
    bowler_id: Optional[int]
    non_striker_id: Optional[int]
    batter_runs: int
    extras: int
    total_runs: int
    extras_detail: Optional[dict]
    wicket_detail: Optional[list[dict]]
    data_status: DataVerificationStatus
    source_name: Optional[str]


class PartnershipRead(ORMModel):
    id: int
    match_id: int
    innings_number: int
    partnership_number: int
    player_a_id: Optional[int]
    player_b_id: Optional[int]
    runs: int
    balls: Optional[int]
    wickets: int
    data_status: DataVerificationStatus
    source_name: Optional[str]


class MatchScorecardRead(BaseModel):
    match_id: int
    innings: list[MatchInningsRead]
    batting: list[BattingInningsRead]
    bowling: list[BowlingInningsRead]
    fielding: list[FieldingPerformanceRead]
    partnerships: list[PartnershipRead]
    deliveries: list[DeliveryEventRead]


class ImportErrorRead(ORMModel):
    id: int
    row_number: Optional[int]
    entity_type: Optional[str]
    code: str
    message: str


class ImportStatusRead(BaseModel):
    id: int
    name: str
    source_name: str
    status: ImportStatus
    data_status: DataVerificationStatus
    rows_total: int
    rows_accepted: int
    rows_rejected: int
    duplicate_rows: int
    retry_count: int
    last_error: Optional[str]
    freshness_at: Optional[datetime]
    completed_at: Optional[datetime]
    summary: Optional[dict]
    errors: list[ImportErrorRead] = Field(default_factory=list)


class DataSourceRead(BaseModel):
    name: str
    status: str
    access_mode: str
    coverage: str
    attribution: Optional[str] = None
    license_url: Optional[str] = None
    documentation_url: Optional[str] = None
    account_url: Optional[str] = None
    database_ingestion: Optional[bool] = None


class PlayerProfileCreate(BaseModel):
    date_of_birth: Optional[date] = None
    birth_place: Optional[str] = Field(default=None, max_length=200)
    country_id: Optional[int] = None
    playing_role: PlayingRole = PlayingRole.UNKNOWN
    status: PlayerStatus = PlayerStatus.UNKNOWN
    batting_style: Optional[str] = Field(default=None, max_length=100)
    bowling_style: Optional[str] = Field(default=None, max_length=100)
    biography: Optional[str] = None
    profile_image_url: Optional[str] = Field(default=None, max_length=1000)
    career_debut_match_id: Optional[int] = None
    external_ids: dict[str, str] = Field(default_factory=dict)


class PlayerProfileRead(ORMModel):
    id: int
    player_id: int
    date_of_birth: Optional[date]
    birth_place: Optional[str]
    country_id: Optional[int]
    playing_role: PlayingRole
    status: PlayerStatus
    batting_style: Optional[str]
    bowling_style: Optional[str]
    biography: Optional[str]
    profile_image_url: Optional[str]
    career_debut_match_id: Optional[int]
    external_ids: Optional[dict]
    created_at: datetime
    updated_at: datetime


class PlayerReadDetailed(PlayerRead):
    profile: Optional[PlayerProfileRead] = None


class CountryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    iso_code: str = Field(min_length=2, max_length=3)


class CountryRead(ORMModel):
    id: int
    name: str
    iso_code: str
    created_at: datetime


class VenueCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    city: Optional[str] = Field(default=None, max_length=150)
    country_id: Optional[int] = None
    external_id: Optional[str] = Field(default=None, max_length=255)


class VenueRead(ORMModel):
    id: int
    name: str
    city: Optional[str]
    country_id: Optional[int]
    external_id: Optional[str]
    created_at: datetime


class PlayerStatisticsCreate(BaseModel):
    scope: StatisticsScope = StatisticsScope.CAREER
    format_id: Optional[int] = None
    competition_id: Optional[int] = None
    season_id: Optional[int] = None
    batting_matches: Optional[int] = Field(default=None, ge=0)
    batting_innings: Optional[int] = Field(default=None, ge=0)
    runs: Optional[int] = Field(default=None, ge=0)
    highest_score: Optional[int] = Field(default=None, ge=0)
    batting_average: Optional[float] = Field(default=None, ge=0)
    batting_strike_rate: Optional[float] = Field(default=None, ge=0)
    centuries: Optional[int] = Field(default=None, ge=0)
    half_centuries: Optional[int] = Field(default=None, ge=0)
    fours: Optional[int] = Field(default=None, ge=0)
    sixes: Optional[int] = Field(default=None, ge=0)
    not_outs: Optional[int] = Field(default=None, ge=0)
    bowling_matches: Optional[int] = Field(default=None, ge=0)
    bowling_innings: Optional[int] = Field(default=None, ge=0)
    overs: Optional[float] = Field(default=None, ge=0)
    maidens: Optional[int] = Field(default=None, ge=0)
    runs_conceded: Optional[int] = Field(default=None, ge=0)
    wickets: Optional[int] = Field(default=None, ge=0)
    bowling_average: Optional[float] = Field(default=None, ge=0)
    economy: Optional[float] = Field(default=None, ge=0)
    bowling_strike_rate: Optional[float] = Field(default=None, ge=0)
    best_bowling_overs: Optional[float] = Field(default=None, ge=0)
    best_bowling_wickets: Optional[int] = Field(default=None, ge=0)
    best_bowling_runs: Optional[int] = Field(default=None, ge=0)
    five_wicket_hauls: Optional[int] = Field(default=None, ge=0)
    catches: Optional[int] = Field(default=None, ge=0)
    stumpings: Optional[int] = Field(default=None, ge=0)
    run_outs: Optional[int] = Field(default=None, ge=0)
    data_status: DataVerificationStatus = DataVerificationStatus.UNVERIFIED
    source_name: Optional[str] = Field(default=None, max_length=200)
    source_url: Optional[str] = Field(default=None, max_length=1000)


class PlayerStatisticsRead(ORMModel):
    id: int
    player_id: int
    scope: StatisticsScope
    format_id: Optional[int]
    competition_id: Optional[int]
    season_id: Optional[int]
    batting_matches: Optional[int]
    batting_innings: Optional[int]
    runs: Optional[int]
    highest_score: Optional[int]
    batting_average: Optional[float]
    batting_strike_rate: Optional[float]
    centuries: Optional[int]
    half_centuries: Optional[int]
    fours: Optional[int]
    sixes: Optional[int]
    not_outs: Optional[int]
    bowling_matches: Optional[int]
    bowling_innings: Optional[int]
    overs: Optional[float]
    maidens: Optional[int]
    runs_conceded: Optional[int]
    wickets: Optional[int]
    bowling_average: Optional[float]
    economy: Optional[float]
    bowling_strike_rate: Optional[float]
    best_bowling_overs: Optional[float]
    best_bowling_wickets: Optional[int]
    best_bowling_runs: Optional[int]
    five_wicket_hauls: Optional[int]
    catches: Optional[int]
    stumpings: Optional[int]
    run_outs: Optional[int]
    data_status: DataVerificationStatus
    source_name: Optional[str]
    source_url: Optional[str]
    last_verified_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class PlayerMilestoneCreate(BaseModel):
    format_id: Optional[int] = None
    milestone_type: str = Field(min_length=1, max_length=100)
    record_value: str = Field(min_length=1, max_length=100)
    achieved_on: Optional[date] = None
    match_id: Optional[int] = None
    data_status: DataVerificationStatus = DataVerificationStatus.UNVERIFIED
    source_name: Optional[str] = Field(default=None, max_length=200)
    source_url: Optional[str] = Field(default=None, max_length=1000)
    details: Optional[dict] = None


class PlayerMilestoneRead(ORMModel):
    id: int
    player_id: int
    format_id: Optional[int]
    milestone_type: str
    record_value: str
    achieved_on: Optional[date]
    match_id: Optional[int]
    data_status: DataVerificationStatus
    source_name: Optional[str]
    source_url: Optional[str]
    details: Optional[dict]
