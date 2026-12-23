from uuid import UUID

from sqlalchemy import select

from app.core.pagination import PaginationResponse
from app.core.repository import BaseRepository

from .model import HistoriqueLivraison


class HistoriqueLivraisonRepo(BaseRepository[HistoriqueLivraison]):
    model = HistoriqueLivraison

    def list_historiques(
        self,
        *,
        colis_id: UUID | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[HistoriqueLivraison]:
        stmt = select(HistoriqueLivraison).order_by(
            HistoriqueLivraison.date_changement.desc()
        )
        if colis_id is not None:
            stmt = stmt.where(HistoriqueLivraison.id_colis == colis_id)
        return self.get_paginated(page, page_size, stmt)

    def get_by_colis_id(self, colis_id: UUID) -> list[HistoriqueLivraison]:
        stmt = (
            select(HistoriqueLivraison)
            .where(HistoriqueLivraison.id_colis == colis_id)
            .order_by(HistoriqueLivraison.date_changement.asc())
        )
        return self.get_all(stmt)
