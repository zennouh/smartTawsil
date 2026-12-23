from abc import ABC, abstractmethod
from uuid import UUID

from app.core.pagination import PaginationResponse

from .schemas import HistoriqueResponse


class HistoriqueService(ABC):
    @abstractmethod
    def lister(
        self,
        *,
        colis_id: UUID | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[HistoriqueResponse]: ...

    @abstractmethod
    def obtenir(self, historique_id: UUID) -> HistoriqueResponse: ...

    @abstractmethod
    def lister_par_colis(self, colis_id: UUID) -> list[HistoriqueResponse]: ...
