from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.core.pagination import PaginationResponse

from .exceptions import ClientConflitException, ClientIntrouvableException
from .mapper import to_response
from .models import ClientExpediteur
from .repository import ClientRepository
from .schemas import ClientCreate, ClientResponse, ClientUpdate
from .service import ClientService


class ClientServiceImpl(ClientService):
    def __init__(self, repo: ClientRepository) -> None:
        self.repo = repo

    def _get_or_404(self, client_id: UUID) -> ClientExpediteur:
        client = self.repo.get_by_id(client_id)
        if client is None:
            raise ClientIntrouvableException(client_id)
        return client

    def creer(
        self,
        data: ClientCreate,
        id_utilisateur: UUID | None = None,
        *,
        commit: bool = True,
    ) -> ClientResponse:
        payload = data.model_dump()
        payload["email"] = str(payload["email"]).strip().lower()
        if id_utilisateur is not None:
            payload["id_utilisateur"] = id_utilisateur
        try:
            client = self.repo.create(payload, commit=commit)
        except IntegrityError as exc:
            self.repo.rollback()
            raise ClientConflitException() from exc
        return to_response(client)

    def lister(
        self,
        *,
        query: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[ClientResponse]:
        return self.repo.list_clients(
            query=query,
            page=page,
            page_size=page_size,
        ).to_schema(ClientResponse)

    def obtenir(self, client_id: UUID) -> ClientResponse:
        return to_response(self._get_or_404(client_id))

    def lister_par_utilisateur(self, utilisateur_id: UUID) -> list[ClientResponse]:
        return [
            to_response(client)
            for client in self.repo.list_by_utilisateur_id(utilisateur_id)
        ]

    def modifier(self, client_id: UUID, data: ClientUpdate) -> ClientResponse:
        client = self._get_or_404(client_id)
        payload = data.model_dump(exclude_unset=True)
        if "email" in payload and payload["email"] is not None:
            payload["email"] = str(payload["email"]).strip().lower()
        try:
            updated = self.repo.update(client, payload)
        except IntegrityError as exc:
            self.repo.rollback()
            raise ClientConflitException() from exc
        return to_response(updated)

    def supprimer(self, client_id: UUID) -> None:
        client = self._get_or_404(client_id)
        if client.id_utilisateur is not None:
            raise ClientConflitException(
                "Impossible de supprimer un client lié à un compte. Supprimez d'abord le compte."
            )
        if self.repo.a_des_colis(client_id):
            raise ClientConflitException("Impossible de supprimer un client lié à des colis.")
        self.repo.delete(client)
