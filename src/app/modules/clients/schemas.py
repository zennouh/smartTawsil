from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ClientBase(BaseModel):
    nom: str = Field(min_length=2, max_length=200)
    prenom: str = Field(min_length=2, max_length=200)
    email: EmailStr
    telephone: str = Field(min_length=9, max_length=50)
    adresse: str = Field(min_length=1, max_length=255)


class ClientCreate(ClientBase):
    pass


class ClientUpdate(BaseModel):
    nom: str | None = Field(default=None, min_length=2, max_length=200)
    prenom: str | None = Field(default=None, min_length=2, max_length=200)
    email: EmailStr | None = None
    telephone: str | None = Field(default=None, min_length=9, max_length=50)
    adresse: str | None = Field(default=None, min_length=1, max_length=255)


class ClientResponse(ClientBase):
    id: UUID
    id_utilisateur: UUID | None = None

    model_config = ConfigDict(from_attributes=True)
