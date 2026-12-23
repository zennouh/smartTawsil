from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.core.enums import RoleUtilisateur
from app.core.security import MAX_PASSWORD_BYTES


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class UtilisateurCreate(BaseModel):
    email: EmailStr
    mot_de_passe: str = Field(min_length=8, max_length=72)
    role: RoleUtilisateur
    id_livreur: UUID | None = None
    id_client_expediteur: UUID | None = None

    @field_validator("mot_de_passe")
    @classmethod
    def verifier_octets_mot_de_passe(cls, value: str) -> str:
        if len(value.encode("utf-8")) > MAX_PASSWORD_BYTES:
            raise ValueError(
                f"Le mot de passe ne peut pas dépasser {MAX_PASSWORD_BYTES} octets."
            )
        return value

    @model_validator(mode="after")
    def verifier_liens_role(self) -> "UtilisateurCreate":
        if self.role == RoleUtilisateur.LIVREUR:
            if self.id_livreur is None or self.id_client_expediteur is not None:
                raise ValueError(
                    "Un compte LIVREUR doit avoir id_livreur et ne pas avoir id_client_expediteur."
                )
        elif self.role == RoleUtilisateur.CLIENT:
            if self.id_client_expediteur is None or self.id_livreur is not None:
                raise ValueError(
                    "Un compte CLIENT doit avoir id_client_expediteur et ne pas avoir id_livreur."
                )
        elif self.id_livreur is not None or self.id_client_expediteur is not None:
            raise ValueError(
                "Un compte GESTIONNAIRE ne doit avoir ni id_livreur ni id_client_expediteur."
            )
        return self


class UtilisateurResponse(BaseModel):
    id: UUID
    email: EmailStr
    role: RoleUtilisateur
    id_livreur: UUID | None = None
    id_client_expediteur: UUID | None = None
    date_creation: datetime

    model_config = ConfigDict(from_attributes=True)
