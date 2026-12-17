from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.pagination import PaginationResponse, paginate

from .model import Colis
from .schemas import ColisCreate, ColisUpdate


class ColisRepo:
    def __init__(self, db: Session):
        self.db = db

    def create_colis(self, colis_data: ColisCreate) -> Colis:
        colis = Colis(**colis_data.model_dump(exclude_unset=True))
        self.db.add(colis)
        self.db.commit()
        self.db.refresh(colis)
        return colis

    def get_all_colis(
        self, page: int = 1, page_size: int = 10
    ) -> PaginationResponse[Colis]:
        return paginate(self.db, select(Colis), page, page_size)

    def get_colis_by_id(self, colis_id: UUID) -> Colis | None:
        return self.db.get(Colis, colis_id)

    def update_colis(self, colis: Colis, colis_update: ColisUpdate) -> Colis:
        for key, value in colis_update.model_dump(exclude_unset=True).items():
            setattr(colis, key, value)
        self.db.commit()
        self.db.refresh(colis)
        return colis

    def delete_colis(self, colis: Colis) -> None:
        self.db.delete(colis)
        self.db.commit()