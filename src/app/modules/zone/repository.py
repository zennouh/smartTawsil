from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.pagination import PaginationResponse
from app.core.repository import BaseRepository
from app.modules.colis.model import Colis
from app.modules.delivery.model import Livreur

from .model import Zone


class ZoneRepo(BaseRepository[Zone]):
    model = Zone

    def list_zones(
        self,
        *,
        query: str | None = None,
        order: str = "asc",
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[Zone]:
        order_col = Zone.name.asc() if order == "asc" else Zone.name.desc()
        stmt = select(Zone).options(selectinload(Zone.livreurs)).order_by(order_col)
        if query:
            stmt = stmt.where(Zone.name.icontains(query))
        return self.get_paginated(page, page_size, stmt)

    def has_livreurs(self, zone_id: UUID) -> bool:
        return self.db.scalar(select(Livreur.id).where(Livreur.zone_id == zone_id).limit(1)) is not None

    def has_colis(self, zone_id: UUID) -> bool:
        return self.db.scalar(select(Colis.id).where(Colis.id_zone == zone_id).limit(1)) is not None
