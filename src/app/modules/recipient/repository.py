from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.pagination import PaginationResponse, paginate

from .model import Destinataire
from .schemas import DestinataireCreate, DestinataireUpdate


class DestinataireRepo:
    def __init__(self, db: Session):
        self.db = db

    def create_destinataire(self, destinataire_data: DestinataireCreate) -> Destinataire:
        destinataire = Destinataire(**destinataire_data.model_dump())
        self.db.add(destinataire)
        self.db.commit()
        self.db.refresh(destinataire)
        return destinataire

    def get_all_destinataires(
        self, page: int = 1, page_size: int = 10
    ) -> PaginationResponse[Destinataire]:
        return paginate(self.db, select(Destinataire), page, page_size)

    def get_destinataire_by_id(self, destinataire_id: UUID) -> Destinataire | None:
        return self.db.get(Destinataire, destinataire_id)

    def get_destinataire_by_user_id(self, user_id: UUID) -> Destinataire | None:
        stmt = select(Destinataire).where(Destinataire.user_id == user_id)
        return self.db.scalar(stmt)

    def update_destinataire(
        self, destinataire: Destinataire, destinataire_update: DestinataireUpdate
    ) -> Destinataire:
        for key, value in destinataire_update.model_dump(exclude_unset=True).items():
            setattr(destinataire, key, value)
        self.db.commit()
        self.db.refresh(destinataire)
        return destinataire

    def delete_destinataire(self, destinataire: Destinataire) -> None:
        self.db.delete(destinataire)
        self.db.commit()
