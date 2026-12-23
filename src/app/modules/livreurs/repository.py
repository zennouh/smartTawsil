from uuid import UUID

from sqlalchemy import func, or_, select

from app.core.enums import StatutColis
from app.core.pagination import PaginationResponse
from app.core.repository import BaseRepository
from app.modules.colis.models import Colis

from .models import Livreur


class LivreurRepository(BaseRepository[Livreur]):
    model = Livreur

    def list_livreurs(
        self,
        *,
        query: str | None = None,
        zone_id: UUID | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[Livreur]:
        stmt = select(Livreur).order_by(Livreur.nom.asc(), Livreur.prenom.asc())
        if zone_id is not None:
            stmt = stmt.where(Livreur.id_zone == zone_id)
        if query:
            stmt = stmt.where(
                or_(
                    Livreur.nom.icontains(query),
                    Livreur.prenom.icontains(query),
                    Livreur.telephone.icontains(query),
                    Livreur.vehicule.icontains(query),
                )
            )
        return self.get_paginated(page, page_size, stmt)

    def a_des_colis(self, livreur_id: UUID) -> bool:
        return (
            self.db.scalar(
                select(Colis.id).where(Colis.id_livreur == livreur_id).limit(1)
            )
            is not None
        )

    def compter_colis_non_livres(self, livreur_id: UUID) -> int:
        stmt = select(func.count(Colis.id)).where(
            Colis.id_livreur == livreur_id,
            Colis.statut != StatutColis.LIVRE.value,
        )
        return self.db.scalar(stmt) or 0
