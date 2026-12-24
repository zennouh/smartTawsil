from uuid import UUID

from sqlalchemy import select

from app.core.pagination import PaginationResponse
from app.core.repository import BaseRepository
from app.modules.colis.models import Colis

from .models import Destinataire


class DestinataireRepository(BaseRepository[Destinataire]):
    model = Destinataire

    def list_destinataires(
        self,
        *,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[Destinataire]:
        stmt = select(Destinataire).order_by(
            Destinataire.nom.asc(), Destinataire.prenom.asc()
        )
        return self.get_paginated(page, page_size, stmt)

    def list_by_utilisateur_id(self, utilisateur_id: UUID) -> list[Destinataire]:
        return list(
            self.db.scalars(
                select(Destinataire).where(Destinataire.id_utilisateur == utilisateur_id)
            ).all()
        )

    def a_des_colis(self, destinataire_id: UUID) -> bool:
        return (
            self.db.scalar(
                select(Colis.id)
                .where(Colis.id_destinataire == destinataire_id)
                .limit(1)
            )
            is not None
        )
