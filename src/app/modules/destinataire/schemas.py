from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DestinataireCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    last_name: str = Field(min_length=2, max_length=200)
    email: str = Field(min_length=3, max_length=200)
    telephone: str = Field(max_length=200)
    adress: str = Field(min_length=1, max_length=200)


class DestinataireUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    last_name: str | None = Field(default=None, min_length=2, max_length=200)
    email: str | None = Field(default=None, min_length=3, max_length=200)
    telephone: str | None = Field(default=None, max_length=200)
    adress: str | None = Field(default=None, min_length=1, max_length=200)


class DestinataireResponse(DestinataireCreate):
    id: UUID

    model_config = ConfigDict(from_attributes=True)