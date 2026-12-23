from uuid import UUID

from sqlalchemy import or_, select

from app.core import StatutEnum
from app.core.pagination import PaginationResponse
from app.core.repository import BaseRepository
from app.modules.colis.model import Colis
from app.modules.zone.model import Zone

from .model import Livreur


class LivreurRepo(BaseRepository[Livreur]):
    model = Livreur

    def get_by_user_id(self, user_id: UUID) -> Livreur | None:
        return self.db.scalar(select(Livreur).where(Livreur.user_id == user_id))

    def list_livreurs(
        self,
        *,
        query: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[Livreur]:
        stmt = select(Livreur).order_by(Livreur.name.asc(), Livreur.last_name.asc())
        if query:
            stmt = stmt.where(
                or_(
                    Livreur.name.icontains(query),
                    Livreur.last_name.icontains(query),
                    Livreur.telephone.icontains(query),
                    Livreur.vehicule.icontains(query),
                )
            )
        return self.get_paginated(page, page_size, stmt)

    def zone_exists(self, zone_id: UUID) -> bool:
        return self.db.get(Zone, zone_id) is not None

    def has_colis(self, livreur_id: UUID) -> bool:
        return (
            self.db.scalar(
                select(Colis.id).where(Colis.id_livreur == livreur_id).limit(1)
            )
            is not None
        )

    def has_undelivered_colis(self, livreur_id: UUID) -> bool:
        stmt = (
            select(Colis.id)
            .where(
                Colis.id_livreur == livreur_id,
                Colis.statut != StatutEnum.LIVRE.value,
            )
            .limit(1)
        )
        return self.db.scalar(stmt) is not None
