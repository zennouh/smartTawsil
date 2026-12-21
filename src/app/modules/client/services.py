from uuid import UUID

from app.core import NotFoundException
from app.core.pagination import PaginationResponse

from .repository import ClientExpRepo
from .schemas import ClientExpCreate, ClientExpResponse, ClientExpUpdate


class ClientExpService:
    def __init__(self, repo: ClientExpRepo):
        self.repo = repo

    def create_client_expediteur(self, client_data: ClientExpCreate) -> ClientExpResponse:
        client = self.repo.create_client_expediteur(client_data)
        return ClientExpResponse.model_validate(client)

    def get_all_client_expediteurs(
        self, page: int = 1, page_size: int = 10
    ) -> PaginationResponse[ClientExpResponse]:
        result = self.repo.get_all_client_expediteurs(page, page_size)
        result.data = [ClientExpResponse.model_validate(client) for client in result.data]
        return result

    def get_client_expediteur_by_id(self, client_id: UUID) -> ClientExpResponse:
        client = self.repo.get_client_expediteur_by_id(client_id)
        if client is None:
            raise NotFoundException(
                f"There is no client expediteur with this id: {client_id}"
            )
        return ClientExpResponse.model_validate(client)

    def update_client_expediteur(
        self, client_id: UUID, client_update: ClientExpUpdate
    ) -> ClientExpResponse:
        client = self.repo.get_client_expediteur_by_id(client_id)
        if client is None:
            raise NotFoundException(
                f"There is no client expediteur with this id: {client_id}"
            )
        return ClientExpResponse.model_validate(
            self.repo.update_client_expediteur(client, client_update)
        )

    def delete_client_expediteur(self, client_id: UUID) -> None:
        client = self.repo.get_client_expediteur_by_id(client_id)
        if client is None:
            raise NotFoundException(
                f"There is no client expediteur with this id: {client_id}"
            )
        self.repo.delete_client_expediteur(client)