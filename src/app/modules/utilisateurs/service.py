from abc import ABC, abstractmethod
from uuid import UUID

from app.core.enums import RoleUtilisateur
from app.core.pagination import PaginationResponse

from .schemas import TokenResponse, UtilisateurCreate, UtilisateurResponse


class UtilisateurService(ABC):
    @abstractmethod
    def login(self, email: str, mot_de_passe: str) -> TokenResponse: ...

    @abstractmethod
    def creer_gestionnaire(self, email: str, mot_de_passe: str) -> UtilisateurResponse: ...

    @abstractmethod
    def creer(self, data: UtilisateurCreate) -> UtilisateurResponse: ...

    @abstractmethod
    def lister(
        self,
        *,
        role: RoleUtilisateur | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[UtilisateurResponse]: ...

    @abstractmethod
    def obtenir(self, utilisateur_id: UUID) -> UtilisateurResponse: ...

    @abstractmethod
    def supprimer(self, utilisateur_id: UUID, acteur_id: UUID) -> None: ...
