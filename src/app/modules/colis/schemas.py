from datetime import datetime
from uuid import UUID

from app.core import StatutEnum, PrioriteEnum
from pydantic import BaseModel, ConfigDict, Field


class ColisCreate(BaseModel):
    numero_suivi: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1)
    poids: float = Field(gt=0)
    statut: StatutEnum
    priorite: PrioriteEnum
    ville_destination: str = Field(min_length=1, max_length=100)
    date_creation: datetime | None = None
    chemin_preuve_livraison: str | None = Field(default=None, max_length=255)
    id_client_expediteur: UUID
    id_destinataire: UUID
    id_zone: UUID
    id_livreur: UUID | None = None


class ColisUpdate(BaseModel):
    numero_suivi: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, min_length=1)
    poids: float | None = Field(default=None, gt=0)
    statut: StatutEnum | None = Field(default=None)
    priorite: PrioriteEnum | None = Field(default=None)
    ville_destination: str | None = Field(default=None, min_length=1, max_length=100)
    date_creation: datetime | None = None
    chemin_preuve_livraison: str | None = Field(default=None, max_length=255)
    id_client_expediteur: UUID | None = None
    id_destinataire: UUID | None = None
    id_zone: UUID | None = None
    id_livreur: UUID | None = None


class ColisResponse(ColisCreate):
    id: UUID
    date_creation: datetime

    model_config = ConfigDict(from_attributes=True)