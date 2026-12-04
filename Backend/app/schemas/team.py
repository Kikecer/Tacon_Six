from pydantic import BaseModel, ConfigDict, Field, field_validator


class TeamCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=150)
    country: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    competition_id: int | None = Field(default=None, gt=0)
    is_active: bool = True


class TeamUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=150)
    country: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    competition_id: int | None = Field(default=None, gt=0)
    is_active: bool | None = None

    @field_validator("name", "is_active")
    @classmethod
    def reject_null_required_fields(cls, value):
        if value is None:
            raise ValueError("El campo no puede ser nulo.")
        return value


class TeamRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    country: str | None
    city: str | None
    competition_id: int | None
    is_active: bool
