from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SeasonCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    competition_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=50)
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool = False


class SeasonUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    competition_id: int | None = Field(default=None, gt=0)
    name: str | None = Field(default=None, min_length=1, max_length=50)
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool | None = None

    @field_validator("competition_id", "name", "is_current")
    @classmethod
    def reject_null_required_fields(cls, value):
        if value is None:
            raise ValueError("El campo no puede ser nulo.")
        return value


class SeasonRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    competition_id: int
    name: str
    start_date: date | None
    end_date: date | None
    is_current: bool
