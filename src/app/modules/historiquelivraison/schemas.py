from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class HistoriqueLivraisonCreate(BaseModel):
    statut: str = Field(min_length=1, max_length=50)
    date_changement: datetime | None = None
    commentaire: str | None = None
    id_colis: UUID


class HistoriqueLivraisonUpdate(BaseModel):
    statut: str | None = Field(default=None, min_length=1, max_length=50)
    date_changement: datetime | None = None
    commentaire: str | None = None
    id_colis: UUID | None = None


class HistoriqueLivraisonResponse(HistoriqueLivraisonCreate):
    id: UUID
    date_changement: datetime

    model_config = ConfigDict(from_attributes=True)