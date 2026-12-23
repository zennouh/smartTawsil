from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class DestinataireCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    last_name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    telephone: str = Field(min_length=9, max_length=200)
    adress: str = Field(min_length=1, max_length=200)


class DestinataireUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    last_name: str | None = Field(default=None, min_length=2, max_length=200)
    email: EmailStr | None = None
    telephone: str | None = Field(default=None, min_length=9, max_length=200)
    adress: str | None = Field(default=None, min_length=1, max_length=200)


class DestinataireResponse(DestinataireCreate):
    id: UUID

    model_config = ConfigDict(from_attributes=True)
