from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class HistoriqueResponse(BaseModel):
    id: UUID
    id_colis: UUID
    statut: str
    date_changement: datetime
    commentaire: str | None = None

    model_config = ConfigDict(from_attributes=True)
