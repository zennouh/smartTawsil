from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core import PrioriteEnum, StatutEnum

ColisSortField = Literal[
    "date_creation",
    "statut",
    "priorite",
    "poids",
    "ville_destination",
    "numero_suivi",
]


class ColisCreate(BaseModel):
    description: str = Field(min_length=1)
    poids: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    priorite: PrioriteEnum = PrioriteEnum.NORMALE
    ville_destination: str = Field(min_length=1, max_length=100)
    id_client_expediteur: UUID | None = None
    id_destinataire: UUID
    id_zone: UUID


class ColisUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str | None = Field(default=None, min_length=1)
    poids: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    priorite: PrioriteEnum | None = None
    ville_destination: str | None = Field(default=None, min_length=1, max_length=100)
    id_destinataire: UUID | None = None
    id_zone: UUID | None = None


class AffectationLivreurRequest(BaseModel):
    id_livreur: UUID


class StatutTransitionRequest(BaseModel):
    statut: StatutEnum
    commentaire: str | None = Field(default=None, max_length=500)


class ColisResponse(BaseModel):
    id: UUID
    numero_suivi: str
    description: str
    poids: Decimal
    statut: StatutEnum
    priorite: PrioriteEnum
    ville_destination: str
    date_creation: datetime
    chemin_preuve_livraison: str | None = None
    id_client_expediteur: UUID
    id_destinataire: UUID
    id_zone: UUID
    id_livreur: UUID | None = None

    model_config = ConfigDict(from_attributes=True)


class EtapeSuiviResponse(BaseModel):
    statut: str
    date_changement: datetime

    model_config = ConfigDict(from_attributes=True)


class SuiviColisResponse(BaseModel):
    numero_suivi: str
    statut: StatutEnum
    priorite: PrioriteEnum
    ville_destination: str
    date_creation: datetime
    historique: list[EtapeSuiviResponse]
