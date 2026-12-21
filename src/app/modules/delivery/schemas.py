
from pydantic import BaseModel, ConfigDict, Field
from uuid import UUID

# from app.modules.zone.schemas import LivreurZoneResponse


class LivreurBase(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    last_name: str = Field(min_length=2, max_length=200)
    telephone: str = Field(min_length=9)
    vehicule: str = Field(max_length=200)


class LivreurCreate(LivreurBase):
    zone_id: UUID


class LivreurUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    last_name: str | None = Field(default=None, min_length=2, max_length=200)
    telephone: str | None = Field(default=None, max_length=200)
    vehicule: str | None = Field(default=None, max_length=200)
    zone_id: UUID | None = None


class LivreurResponse(LivreurBase):
    id: UUID
    # zone : LivreurZoneResponse | None = None

    model_config = ConfigDict(from_attributes=True)

class LivreurZoneResponse(BaseModel):
    name: str | None = None
    code_postal: int | None = None    
    model_config = ConfigDict(from_attributes=True)     