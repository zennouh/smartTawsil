from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LivreurBase(BaseModel):
    nom: str = Field(min_length=2, max_length=200)
    prenom: str = Field(min_length=2, max_length=200)
    telephone: str = Field(min_length=9, max_length=50)
    vehicule: str = Field(min_length=1, max_length=100)
    id_zone: UUID


class LivreurCreate(LivreurBase):
    pass


class LivreurUpdate(BaseModel):
    nom: str | None = Field(default=None, min_length=2, max_length=200)
    prenom: str | None = Field(default=None, min_length=2, max_length=200)
    telephone: str | None = Field(default=None, min_length=9, max_length=50)
    vehicule: str | None = Field(default=None, min_length=1, max_length=100)
    id_zone: UUID | None = None


class LivreurResponse(LivreurBase):
    id: UUID

    model_config = ConfigDict(from_attributes=True)
