from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class DestinataireBase(BaseModel):
    nom: str = Field(min_length=2, max_length=200)
    prenom: str = Field(min_length=2, max_length=200)
    email: EmailStr
    telephone: str = Field(min_length=9, max_length=50)
    adresse: str = Field(min_length=1, max_length=255)


class DestinataireCreate(DestinataireBase):
    pass


class DestinataireUpdate(BaseModel):
    nom: str | None = Field(default=None, min_length=2, max_length=200)
    prenom: str | None = Field(default=None, min_length=2, max_length=200)
    email: EmailStr | None = None
    telephone: str | None = Field(default=None, min_length=9, max_length=50)
    adresse: str | None = Field(default=None, min_length=1, max_length=255)


class DestinataireResponse(DestinataireBase):
    id: UUID
    id_utilisateur: UUID | None = None

    model_config = ConfigDict(from_attributes=True)
