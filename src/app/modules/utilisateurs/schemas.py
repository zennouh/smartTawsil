from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.enums import RoleUtilisateur
from app.core.security import MAX_PASSWORD_BYTES


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class UtilisateurCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nom: str = Field(min_length=2, max_length=200)
    prenom: str = Field(min_length=2, max_length=200)
    email: EmailStr
    telephone: str = Field(min_length=9, max_length=50)
    adresse: str = Field(min_length=1, max_length=255)
    mot_de_passe: str = Field(min_length=8, max_length=72)

    @field_validator("mot_de_passe")
    @classmethod
    def verifier_octets_mot_de_passe(cls, value: str) -> str:
        if len(value.encode("utf-8")) > MAX_PASSWORD_BYTES:
            raise ValueError(
                f"Le mot de passe ne peut pas dépasser {MAX_PASSWORD_BYTES} octets."
            )
        return value


class PromouvoirLivreurRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_livreur: UUID


class ChangerRoleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: RoleUtilisateur
    id: UUID | None = None


class UtilisateurResponse(BaseModel):
    id: UUID
    nom: str | None = None
    prenom: str | None = None
    email: EmailStr
    telephone: str | None = None
    adresse: str | None = None
    role: RoleUtilisateur
    id_livreur: UUID | None = None
    date_creation: datetime

    model_config = ConfigDict(from_attributes=True)
