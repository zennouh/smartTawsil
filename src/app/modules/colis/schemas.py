from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import PrioriteColis, StatutColis

ColisSortField = Literal[
    "date_creation",
    "statut",
    "priorite",
    "poids",
    "ville_destination",
    "numero_suivi",
]

ParticipantRole = Literal["all", "sender", "recipient"]


class ColisCreate(BaseModel):
    description: str = Field(min_length=1)
    poids: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    priorite: PrioriteColis = PrioriteColis.NORMALE
    ville_destination: str = Field(min_length=1, max_length=100)
    id_destinataire: UUID
    id_zone: UUID


class ColisUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str | None = Field(default=None, min_length=1)
    poids: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    priorite: PrioriteColis | None = None
    ville_destination: str | None = Field(default=None, min_length=1, max_length=100)
    id_destinataire: UUID | None = None
    id_zone: UUID | None = None


class AffectationRequest(BaseModel):
    id_livreur: UUID


class ChangementStatutRequest(BaseModel):
    statut: StatutColis
    commentaire: str | None = Field(default=None, max_length=500)


class ColisResponse(BaseModel):
    id: UUID
    numero_suivi: str
    description: str
    poids: Decimal
    statut: StatutColis
    priorite: PrioriteColis
    ville_destination: str
    date_creation: datetime
    chemin_preuve_livraison: str | None = None
    id_client_expediteur: UUID
    id_destinataire: UUID
    id_zone: UUID
    id_livreur: UUID | None = None

    model_config = ConfigDict(from_attributes=True)


class EtapeSuiviResponse(BaseModel):
    """Public tracking step without internal comments."""

    statut: str
    date_changement: datetime

    model_config = ConfigDict(from_attributes=True)


class SuiviColisResponse(BaseModel):
    numero_suivi: str
    statut: StatutColis
    priorite: PrioriteColis
    ville_destination: str
    date_creation: datetime
    etapes: list[EtapeSuiviResponse]
