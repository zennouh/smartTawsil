from abc import ABC, abstractmethod
from uuid import UUID

from app.core.pagination import PaginationResponse

from .schemas import LivreurCreate, LivreurResponse, LivreurUpdate


class LivreurService(ABC):
    @abstractmethod
    def creer(self, data: LivreurCreate) -> LivreurResponse: ...

    @abstractmethod
    def lister(
        self,
        *,
        query: str | None = None,
        zone_id: UUID | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[LivreurResponse]: ...

    @abstractmethod
    def obtenir(self, livreur_id: UUID) -> LivreurResponse: ...

    @abstractmethod
    def modifier(self, livreur_id: UUID, data: LivreurUpdate) -> LivreurResponse: ...

    @abstractmethod
    def supprimer(self, livreur_id: UUID) -> None: ...

    @abstractmethod
    def compter_colis_non_livres(self, livreur_id: UUID) -> int: ...
