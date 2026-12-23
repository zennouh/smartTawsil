from abc import ABC, abstractmethod
from uuid import UUID

from app.core.pagination import PaginationResponse

from .schemas import ZoneCreate, ZoneResponse, ZoneUpdate


class ZoneService(ABC):
    @abstractmethod
    def creer(self, data: ZoneCreate) -> ZoneResponse: ...

    @abstractmethod
    def lister(
        self,
        *,
        query: str | None = None,
        order: str = "asc",
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[ZoneResponse]: ...

    @abstractmethod
    def obtenir(self, zone_id: UUID) -> ZoneResponse: ...

    @abstractmethod
    def modifier(self, zone_id: UUID, data: ZoneUpdate) -> ZoneResponse: ...

    @abstractmethod
    def supprimer(self, zone_id: UUID) -> None: ...
