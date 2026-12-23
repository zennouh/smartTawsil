from abc import ABC, abstractmethod
from uuid import UUID

from app.core.pagination import PaginationResponse

from .schemas import DestinataireCreate, DestinataireResponse, DestinataireUpdate


class DestinataireService(ABC):
    @abstractmethod
    def creer(
        self,
        data: DestinataireCreate,
        id_utilisateur: UUID | None = None,
    ) -> DestinataireResponse: ...

    @abstractmethod
    def lister(
        self,
        *,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[DestinataireResponse]: ...

    @abstractmethod
    def obtenir(self, destinataire_id: UUID) -> DestinataireResponse: ...

    @abstractmethod
    def obtenir_par_utilisateur(self, utilisateur_id: UUID) -> DestinataireResponse | None: ...

    @abstractmethod
    def modifier(
        self,
        destinataire_id: UUID,
        data: DestinataireUpdate,
    ) -> DestinataireResponse: ...

    @abstractmethod
    def supprimer(self, destinataire_id: UUID) -> None: ...
