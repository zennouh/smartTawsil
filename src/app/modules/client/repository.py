from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.pagination import PaginationResponse, paginate

from .model import ClientExp
from .schemas import ClientExpCreate, ClientExpUpdate


class ClientExpRepo:
    def __init__(self, db: Session):
        self.db = db

    def create_client_expediteur(self, client_data: ClientExpCreate) -> ClientExp:
        client = ClientExp(**client_data.model_dump())
        self.db.add(client)
        self.db.commit()
        self.db.refresh(client)
        return client

    def get_all_client_expediteurs(
        self, page: int = 1, page_size: int = 10
    ) -> PaginationResponse[ClientExp]:
        return paginate(self.db, select(ClientExp), page, page_size)

    def get_client_expediteur_by_id(self, client_id: UUID) -> ClientExp | None:
        return self.db.get(ClientExp, client_id)

    def get_client_expediteur_by_user_id(self, user_id: UUID) -> ClientExp | None:
        stmt = select(ClientExp).where(ClientExp.user_id == user_id)
        return self.db.scalar(stmt)

    def update_client_expediteur(
        self, client: ClientExp, client_update: ClientExpUpdate
    ) -> ClientExp:
        for key, value in client_update.model_dump(exclude_unset=True).items():
            setattr(client, key, value)
        self.db.commit()
        self.db.refresh(client)
        return client

    def delete_client_expediteur(self, client: ClientExp) -> None:
        self.db.delete(client)
        self.db.commit()
