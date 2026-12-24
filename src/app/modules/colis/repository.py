from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import false, or_, select
from sqlalchemy.orm import selectinload

from app.core.enums import PrioriteColis, StatutColis
from app.core.pagination import PaginationResponse
from app.core.repository import BaseRepository
from app.modules.clients.models import ClientExpediteur
from app.modules.destinataires.models import Destinataire
from app.modules.historiques.models import HistoriqueLivraison

from .models import Colis

_SORT_COLUMNS = {
    "date_creation": Colis.date_creation,
    "statut": Colis.statut,
    "priorite": Colis.priorite,
    "poids": Colis.poids,
    "ville_destination": Colis.ville_destination,
    "numero_suivi": Colis.numero_suivi,
}


class ColisRepository(BaseRepository[Colis]):
    model = Colis

    def get_by_numero_suivi(self, numero_suivi: str) -> Colis | None:
        stmt = (
            select(Colis)
            .options(selectinload(Colis.historiques))
            .where(Colis.numero_suivi == numero_suivi)
        )
        return self.db.scalar(stmt)

    def get_latest_numero_suivi(self, prefix: str) -> str | None:
        stmt = (
            select(Colis.numero_suivi)
            .where(Colis.numero_suivi.like(f"{prefix}%"))
            .order_by(Colis.numero_suivi.desc())
            .limit(1)
        )
        return self.db.scalar(stmt)

    def save_with_historique(
        self,
        colis: Colis,
        statut: str,
        commentaire: str | None = None,
    ) -> Colis:
        """Persist a parcel change and its history entry in a single transaction."""
        historique = HistoriqueLivraison(
            colis=colis,
            statut=statut,
            commentaire=commentaire,
        )
        try:
            self.db.add_all([colis, historique])
            self.db.commit()
            self.db.refresh(colis)
            return colis
        except Exception:
            self.db.rollback()
            raise

    def get_destinataire_ids_for_client(self, client_id: UUID) -> list[UUID]:
        client = self.db.get(ClientExpediteur, client_id)
        if client is None or client.id_utilisateur is None:
            return []
        stmt = select(Destinataire.id).where(
            Destinataire.id_utilisateur == client.id_utilisateur
        )
        return list(self.db.scalars(stmt).all())

    def list_colis(
        self,
        *,
        query: str | None = None,
        statut: StatutColis | None = None,
        priorite: PrioriteColis | None = None,
        zone_id: UUID | None = None,
        ville: str | None = None,
        livreur_id: UUID | None = None,
        unassigned_only: bool = False,
        client_ids: Sequence[UUID] | None = None,
        destinataire_ids: Sequence[UUID] | None = None,
        participant_role: str | None = None,
        sort_by: str = "date_creation",
        order: str = "asc",
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[Colis]:
        stmt = select(Colis)

        if statut is not None:
            stmt = stmt.where(Colis.statut == statut.value)
        if priorite is not None:
            stmt = stmt.where(Colis.priorite == priorite.value)
        if zone_id is not None:
            stmt = stmt.where(Colis.id_zone == zone_id)
        if ville:
            stmt = stmt.where(Colis.ville_destination.icontains(ville))
        if livreur_id is not None:
            stmt = stmt.where(Colis.id_livreur == livreur_id)
        if unassigned_only:
            stmt = stmt.where(Colis.id_livreur.is_(None))

        if participant_role == "sender":
            stmt = stmt.where(
                Colis.id_client_expediteur.in_(client_ids) if client_ids else false()
            )
        elif participant_role == "recipient":
            stmt = stmt.where(
                Colis.id_destinataire.in_(destinataire_ids)
                if destinataire_ids
                else false()
            )
        elif participant_role == "all":
            conditions = []
            if client_ids:
                conditions.append(Colis.id_client_expediteur.in_(client_ids))
            if destinataire_ids:
                conditions.append(Colis.id_destinataire.in_(destinataire_ids))
            stmt = stmt.where(or_(*conditions) if conditions else false())
        else:
            if client_ids is not None:
                stmt = stmt.where(
                    Colis.id_client_expediteur.in_(client_ids) if client_ids else false()
                )
            if destinataire_ids is not None:
                stmt = stmt.where(
                    Colis.id_destinataire.in_(destinataire_ids)
                    if destinataire_ids
                    else false()
                )

        if query:
            stmt = stmt.where(
                or_(
                    Colis.numero_suivi.icontains(query),
                    Colis.description.icontains(query),
                    Colis.ville_destination.icontains(query),
                )
            )

        sort_column = _SORT_COLUMNS.get(sort_by, Colis.date_creation)
        stmt = stmt.order_by(sort_column.asc() if order == "asc" else sort_column.desc())
        return self.get_paginated(page, page_size, stmt)
