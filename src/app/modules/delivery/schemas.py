from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LivreurBase(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    last_name: str = Field(min_length=2, max_length=200)
    telephone: str = Field(min_length=9, max_length=200)
    vehicule: str = Field(min_length=1, max_length=200)


class LivreurCreate(LivreurBase):
    zone_id: UUID


class LivreurUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    last_name: str | None = Field(default=None, min_length=2, max_length=200)
    telephone: str | None = Field(default=None, min_length=9, max_length=200)
    vehicule: str | None = Field(default=None, min_length=1, max_length=200)
    zone_id: UUID | None = None


class LivreurResponse(LivreurBase):
    id: UUID

    model_config = ConfigDict(from_attributes=True)
