from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from backend.cricket.models import Gender, MatchStatus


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


class TeamRead(ORMModel):
    id: int
    name: str
    short_name: Optional[str]
    country_code: Optional[str]
    gender: Gender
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
    home_team_id: Optional[int] = None
    away_team_id: Optional[int] = None
    match_date: Optional[datetime] = None
    venue: Optional[str] = Field(default=None, max_length=200)
    status: MatchStatus = MatchStatus.SCHEDULED


class MatchRead(ORMModel):
    id: int
    competition_id: Optional[int]
    season_id: Optional[int]
    format_id: Optional[int]
    home_team_id: Optional[int]
    away_team_id: Optional[int]
    match_date: Optional[datetime]
    venue: Optional[str]
    status: MatchStatus
    created_at: datetime
    updated_at: datetime
