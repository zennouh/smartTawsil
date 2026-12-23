from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.delivery.schemas import LivreurResponse


class ZoneCreate(BaseModel):
    name: str = Field(min_length=5, max_length=200)
    code_postal: int


class ZoneUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=5, max_length=200)
    code_postal: int | None = None


class ZoneResponse(BaseModel):
    id: UUID
    name: str
    code_postal: int
    livreurs: list[LivreurResponse]

    model_config = ConfigDict(from_attributes=True)
