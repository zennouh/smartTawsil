from uuid import UUID

from sqlalchemy import select

from app.core.pagination import PaginationResponse
from app.core.repository import BaseRepository
from app.modules.colis.models import Colis
from app.modules.livreurs.models import Livreur

from .models import Zone


class ZoneRepository(BaseRepository[Zone]):
    model = Zone

    def list_zones(
        self,
        *,
        query: str | None = None,
        order: str = "asc",
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[Zone]:
        order_col = Zone.nom.asc() if order == "asc" else Zone.nom.desc()
        stmt = select(Zone).order_by(order_col)
        if query:
            stmt = stmt.where(Zone.nom.icontains(query) | Zone.code_postal.icontains(query))
        return self.get_paginated(page, page_size, stmt)

    def a_des_livreurs(self, zone_id: UUID) -> bool:
        return self.db.scalar(select(Livreur.id).where(Livreur.id_zone == zone_id).limit(1)) is not None

    def a_des_colis(self, zone_id: UUID) -> bool:
        return self.db.scalar(select(Colis.id).where(Colis.id_zone == zone_id).limit(1)) is not None
