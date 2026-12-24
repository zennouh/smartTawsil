from abc import ABC, abstractmethod
from uuid import UUID

from app.core.pagination import PaginationResponse

from .schemas import ClientCreate, ClientResponse, ClientUpdate


class ClientService(ABC):
    @abstractmethod
    def creer(
        self,
        data: ClientCreate,
        id_utilisateur: UUID | None = None,
        *,
        commit: bool = True,
    ) -> ClientResponse: ...

    @abstractmethod
    def lister(
        self,
        *,
        query: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[ClientResponse]: ...

    @abstractmethod
    def obtenir(self, client_id: UUID) -> ClientResponse: ...

    @abstractmethod
    def lister_par_utilisateur(self, utilisateur_id: UUID) -> list[ClientResponse]: ...

    @abstractmethod
    def modifier(self, client_id: UUID, data: ClientUpdate) -> ClientResponse: ...

    @abstractmethod
    def supprimer(self, client_id: UUID) -> None: ...
