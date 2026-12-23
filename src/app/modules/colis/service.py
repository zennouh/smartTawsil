from abc import ABC, abstractmethod
from uuid import UUID

from fastapi import UploadFile

from app.core.enums import PrioriteColis, StatutColis
from app.core.pagination import PaginationResponse
from app.modules.historiques.schemas import HistoriqueResponse

from .schemas import (
    ChangementStatutRequest,
    ColisCreate,
    ColisResponse,
    ColisUpdate,
    SuiviColisResponse,
)


class ColisService(ABC):
    @abstractmethod
    def creer_pour_client(self, client_id: UUID, data: ColisCreate) -> ColisResponse: ...

    @abstractmethod
    def lister_pour_client(
        self,
        client_id: UUID,
        *,
        destinataire_id: UUID | None = None,
        role: str = "all",
        statut: StatutColis | None = None,
        priorite: PrioriteColis | None = None,
        zone_id: UUID | None = None,
        ville: str | None = None,
        sort_by: str = "date_creation",
        order: str = "desc",
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[ColisResponse]: ...

    @abstractmethod
    def lister_pour_livreur(
        self,
        livreur_id: UUID,
        *,
        statut: StatutColis | None = None,
        priorite: PrioriteColis | None = None,
        zone_id: UUID | None = None,
        ville: str | None = None,
        sort_by: str = "date_creation",
        order: str = "desc",
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[ColisResponse]: ...

    @abstractmethod
    def lister(
        self,
        *,
        query: str | None = None,
        statut: StatutColis | None = None,
        priorite: PrioriteColis | None = None,
        zone_id: UUID | None = None,
        ville: str | None = None,
        livreur_id: UUID | None = None,
        sort_by: str = "date_creation",
        order: str = "asc",
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[ColisResponse]: ...

    @abstractmethod
    def obtenir(self, colis_id: UUID) -> ColisResponse: ...

    @abstractmethod
    def modifier(self, colis_id: UUID, data: ColisUpdate) -> ColisResponse: ...

    @abstractmethod
    def supprimer(self, colis_id: UUID) -> None: ...

    @abstractmethod
    def affecter_livreur(self, colis_id: UUID, livreur_id: UUID) -> ColisResponse: ...

    @abstractmethod
    def changer_statut(
        self,
        livreur_id: UUID,
        colis_id: UUID,
        data: ChangementStatutRequest,
    ) -> ColisResponse: ...

    @abstractmethod
    async def deposer_preuve(
        self,
        livreur_id: UUID,
        colis_id: UUID,
        fichier: UploadFile,
    ) -> ColisResponse: ...

    @abstractmethod
    def historique(self, colis_id: UUID) -> list[HistoriqueResponse]: ...

    @abstractmethod
    def suivre(self, numero_suivi: str) -> SuiviColisResponse: ...
