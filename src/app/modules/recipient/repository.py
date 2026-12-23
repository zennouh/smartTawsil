from uuid import UUID

from sqlalchemy import select

from app.core.repository import BaseRepository
from app.modules.colis.model import Colis

from .model import Destinataire


class DestinataireRepo(BaseRepository[Destinataire]):
    model = Destinataire

    def get_by_user_id(self, user_id: UUID) -> Destinataire | None:
        return self.db.scalar(
            select(Destinataire).where(Destinataire.user_id == user_id)
        )

    def has_colis(self, destinataire_id: UUID) -> bool:
        return (
            self.db.scalar(
                select(Colis.id)
                .where(Colis.id_destinataire == destinataire_id)
                .limit(1)
            )
            is not None
        )
