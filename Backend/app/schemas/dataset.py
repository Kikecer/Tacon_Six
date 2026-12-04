
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class DatasetType(str, Enum):
    HISTORICAL_RESULTS = "historical_results"
    PLAYER_STATISTICS = "player_statistics"
    BETTING_ODDS = "betting_odds"
    SIMULATED_PARTICIPATION = "simulated_participation"


class DatasetStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"


class DatasetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    dataset_type: DatasetType

    competition_id: Optional[int] = None
    season_id: Optional[int] = None

    description: Optional[str] = None


class DatasetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    original_filename: str
    file_format: str
    dataset_type: str

    competition_id: Optional[int] = None
    season_id: Optional[int] = None

    status: str
    total_rows: int
    valid_rows: int
    invalid_rows: int

    description: Optional[str] = None
    uploaded_at: datetime


class HistoricalResultsProcessResponse(BaseModel):
    dataset_id: int
    total_rows: int
    imported_rows: int
    rejected_rows: int
    duplicate_rows: int
    status: DatasetStatus
    errors: list[str] = Field(default_factory=list)
