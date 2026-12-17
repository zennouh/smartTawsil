from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.pagination import PaginationResponse, paginate

from .model import HistoriqueLivraison
from .schemas import HistoriqueLivraisonCreate, HistoriqueLivraisonUpdate


class HistoriqueLivraisonRepo:
    def __init__(self, db: Session):
        self.db = db

    def create_historique(
        self, historique_data: HistoriqueLivraisonCreate
    ) -> HistoriqueLivraison:
        historique = HistoriqueLivraison(
            **historique_data.model_dump(exclude_unset=True)
        )
        self.db.add(historique)
        self.db.commit()
        self.db.refresh(historique)
        return historique

    def get_all_historiques(
        self, page: int = 1, page_size: int = 10
    ) -> PaginationResponse[HistoriqueLivraison]:
        stmt = select(HistoriqueLivraison).order_by(
            HistoriqueLivraison.date_changement.desc()
        )
        return paginate(self.db, stmt, page, page_size)

    def get_historique_by_id(self, historique_id: UUID) -> HistoriqueLivraison | None:
        return self.db.get(HistoriqueLivraison, historique_id)

    def update_historique(
        self,
        historique: HistoriqueLivraison,
        historique_update: HistoriqueLivraisonUpdate,
    ) -> HistoriqueLivraison:
        for key, value in historique_update.model_dump(exclude_unset=True).items():
            setattr(historique, key, value)
        self.db.commit()
        self.db.refresh(historique)
        return historique

    def delete_historique(self, historique: HistoriqueLivraison) -> None:
        self.db.delete(historique)
        self.db.commit()