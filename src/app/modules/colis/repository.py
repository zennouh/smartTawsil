from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload

from app.core import PrioriteEnum, StatutEnum
from app.core.pagination import PaginationResponse
from app.core.repository import BaseRepository
from app.modules.client.model import ClientExp
from app.modules.delivery.model import Livreur
from app.modules.historiquelivraison.model import HistoriqueLivraison
from app.modules.recipient.model import Destinataire
from app.modules.zone.model import Zone

from .model import Colis


class ColisRepo(BaseRepository[Colis]):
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

    def get_client(self, client_id: UUID) -> ClientExp | None:
        return self.db.get(ClientExp, client_id)

    def get_client_by_user_id(self, user_id: UUID) -> ClientExp | None:
        return self.db.scalar(select(ClientExp).where(ClientExp.user_id == user_id))

    def get_destinataire(self, destinataire_id: UUID) -> Destinataire | None:
        return self.db.get(Destinataire, destinataire_id)

    def get_zone(self, zone_id: UUID) -> Zone | None:
        return self.db.get(Zone, zone_id)

    def get_livreur(self, livreur_id: UUID) -> Livreur | None:
        return self.db.get(Livreur, livreur_id)

    def get_livreur_by_user_id(self, user_id: UUID) -> Livreur | None:
        return self.db.scalar(select(Livreur).where(Livreur.user_id == user_id))

    def get_historiques(self, colis_id: UUID) -> list[HistoriqueLivraison]:
        stmt = (
            select(HistoriqueLivraison)
            .where(HistoriqueLivraison.id_colis == colis_id)
            .order_by(HistoriqueLivraison.date_changement.asc())
        )
        return list(self.db.scalars(stmt).all())

    def save_with_historique(
        self,
        colis: Colis,
        statut: str,
        commentaire: str | None = None,
    ) -> Colis:
        """Persist a parcel change and its history row in a single transaction."""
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

    _SORT_COLUMNS = {
        "date_creation": Colis.date_creation,
        "statut": Colis.statut,
        "priorite": Colis.priorite,
        "poids": Colis.poids,
        "ville_destination": Colis.ville_destination,
        "numero_suivi": Colis.numero_suivi,
    }

    def list_colis(
        self,
        *,
        query: str | None = None,
        priorite: PrioriteEnum | None = None,
        statut: StatutEnum | None = None,
        zone_id: UUID | None = None,
        ville: str | None = None,
        livreur_id: UUID | None = None,
        client_id: UUID | None = None,
        sort_by: str = "date_creation",
        order: str = "asc",
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[Colis]:
        stmt = select(Colis)

        if priorite is not None:
            stmt = stmt.where(Colis.priorite == priorite.value)
        if statut is not None:
            stmt = stmt.where(Colis.statut == statut.value)
        if zone_id is not None:
            stmt = stmt.where(Colis.id_zone == zone_id)
        if ville:
            stmt = stmt.where(Colis.ville_destination.icontains(ville))
        if livreur_id is not None:
            stmt = stmt.where(Colis.id_livreur == livreur_id)
        if client_id is not None:
            stmt = stmt.where(Colis.id_client_expediteur == client_id)

        if query:
            stmt = stmt.where(
                or_(
                    Colis.numero_suivi.icontains(query),
                    Colis.description.icontains(query),
                    Colis.ville_destination.icontains(query),
                )
            )

        sort_column = self._SORT_COLUMNS.get(sort_by, Colis.date_creation)
        stmt = stmt.order_by(sort_column.asc() if order == "asc" else sort_column.desc())
        return self.get_paginated(page, page_size, stmt)
