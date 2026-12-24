from uuid import UUID

from sqlalchemy import or_, select

from app.core.pagination import PaginationResponse
from app.core.repository import BaseRepository
from app.modules.colis.models import Colis

from .models import ClientExpediteur


class ClientRepository(BaseRepository[ClientExpediteur]):
    model = ClientExpediteur

    def list_by_utilisateur_id(self, utilisateur_id: UUID) -> list[ClientExpediteur]:
        return list(
            self.db.scalars(
                select(ClientExpediteur).where(
                    ClientExpediteur.id_utilisateur == utilisateur_id
                )
            ).all()
        )

    def list_clients(
        self,
        *,
        query: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[ClientExpediteur]:
        stmt = select(ClientExpediteur).order_by(
            ClientExpediteur.nom.asc(), ClientExpediteur.prenom.asc()
        )
        if query:
            stmt = stmt.where(
                or_(
                    ClientExpediteur.nom.icontains(query),
                    ClientExpediteur.prenom.icontains(query),
                    ClientExpediteur.email.icontains(query),
                    ClientExpediteur.telephone.icontains(query),
                )
            )
        return self.get_paginated(page, page_size, stmt)

    def a_des_colis(self, client_id: UUID) -> bool:
        return (
            self.db.scalar(
                select(Colis.id)
                .where(Colis.id_client_expediteur == client_id)
                .limit(1)
            )
            is not None
        )
