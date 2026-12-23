from uuid import UUID

from sqlalchemy import or_, select

from app.core.pagination import PaginationResponse
from app.core.repository import BaseRepository
from app.modules.colis.model import Colis

from .model import ClientExp


class ClientExpRepo(BaseRepository[ClientExp]):
    model = ClientExp

    def get_by_user_id(self, user_id: UUID) -> ClientExp | None:
        return self.db.scalar(select(ClientExp).where(ClientExp.user_id == user_id))

    def list_clients(
        self,
        *,
        query: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[ClientExp]:
        stmt = select(ClientExp)
        if query:
            stmt = stmt.where(
                or_(
                    ClientExp.name.icontains(query),
                    ClientExp.last_name.icontains(query),
                    ClientExp.email.icontains(query),
                    ClientExp.telephone.icontains(query),
                )
            )
        return self.get_paginated(page, page_size, stmt)

    def has_colis(self, client_id: UUID) -> bool:
        return (
            self.db.scalar(
                select(Colis.id).where(Colis.id_client_expediteur == client_id).limit(1)
            )
            is not None
        )
