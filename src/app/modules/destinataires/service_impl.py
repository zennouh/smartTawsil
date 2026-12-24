from uuid import UUID

from app.core.pagination import PaginationResponse

from .exceptions import (
    DestinataireIntrouvableException,
    DestinataireSuppressionInterditeException,
)
from .mapper import to_response
from .models import Destinataire
from .repository import DestinataireRepository
from .schemas import DestinataireCreate, DestinataireResponse, DestinataireUpdate
from .service import DestinataireService


class DestinataireServiceImpl(DestinataireService):
    def __init__(self, repo: DestinataireRepository) -> None:
        self.repo = repo

    def _get_or_404(self, destinataire_id: UUID) -> Destinataire:
        destinataire = self.repo.get_by_id(destinataire_id)
        if destinataire is None:
            raise DestinataireIntrouvableException(destinataire_id)
        return destinataire

    def creer(
        self,
        data: DestinataireCreate,
        id_utilisateur: UUID | None = None,
        *,
        commit: bool = True,
    ) -> DestinataireResponse:
        payload = data.model_dump()
        payload["email"] = str(payload["email"]).strip().lower()
        if id_utilisateur is not None:
            payload["id_utilisateur"] = id_utilisateur
        return to_response(self.repo.create(payload, commit=commit))

    def lister(
        self,
        *,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[DestinataireResponse]:
        return self.repo.list_destinataires(page=page, page_size=page_size).to_schema(
            DestinataireResponse
        )

    def obtenir(self, destinataire_id: UUID) -> DestinataireResponse:
        return to_response(self._get_or_404(destinataire_id))

    def obtenir_ou_none(self, destinataire_id: UUID) -> DestinataireResponse | None:
        destinataire = self.repo.get_by_id(destinataire_id)
        return to_response(destinataire) if destinataire is not None else None

    def lister_par_utilisateur(
        self, utilisateur_id: UUID
    ) -> list[DestinataireResponse]:
        return [
            to_response(destinataire)
            for destinataire in self.repo.list_by_utilisateur_id(utilisateur_id)
        ]

    def modifier(
        self,
        destinataire_id: UUID,
        data: DestinataireUpdate,
    ) -> DestinataireResponse:
        destinataire = self._get_or_404(destinataire_id)
        payload = data.model_dump(exclude_unset=True)
        if "email" in payload and payload["email"] is not None:
            payload["email"] = str(payload["email"]).strip().lower()
        return to_response(self.repo.update(destinataire, payload))

    def supprimer(self, destinataire_id: UUID) -> None:
        destinataire = self._get_or_404(destinataire_id)
        if self.repo.a_des_colis(destinataire_id):
            raise DestinataireSuppressionInterditeException()
        self.repo.delete(destinataire)
