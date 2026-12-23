from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ZoneCreate(BaseModel):
    nom: str = Field(min_length=2, max_length=200)
    code_postal: str = Field(min_length=2, max_length=20)


class ZoneUpdate(BaseModel):
    nom: str | None = Field(default=None, min_length=2, max_length=200)
    code_postal: str | None = Field(default=None, min_length=2, max_length=20)


class ZoneResponse(BaseModel):
    id: UUID
    nom: str
    code_postal: str

    model_config = ConfigDict(from_attributes=True)
