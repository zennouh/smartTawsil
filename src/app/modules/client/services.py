from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.core import ConflictException, NotFoundException
from app.core.pagination import PaginationResponse

from .model import ClientExp
from .repository import ClientExpRepo
from .schemas import ClientExpResponse, ClientExpUpdate


class ClientExpService:
    def __init__(self, repo: ClientExpRepo) -> None:
        self.repo = repo

    def get_all_client_expediteurs(
        self,
        *,
        query: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[ClientExpResponse]:
        return self.repo.list_clients(
            query=query,
            page=page,
            page_size=page_size,
        ).to_schema(ClientExpResponse)

    def update_client_expediteur(
        self,
        client: ClientExp,
        client_update: ClientExpUpdate,
    ) -> ClientExpResponse:
        data = client_update.model_dump(exclude_unset=True)
        if "email" in data and data["email"] is not None:
            normalized_email = str(data["email"]).strip().lower()
            data["email"] = normalized_email
            if client.user is not None:
                client.user.email = normalized_email

        try:
            updated = self.repo.update(client, data)
        except IntegrityError as exc:
            self.repo.rollback()
            raise ConflictException("Email is already in use.") from exc

        return ClientExpResponse.model_validate(updated)

    def delete_client_expediteur(self, client_id: UUID) -> None:
        client = self.repo.get_by_id(client_id)
        if client is None:
            raise NotFoundException(
                f"There is no client expediteur with this id: {client_id}"
            )
        if self.repo.has_colis(client_id):
            raise ConflictException("Cannot delete a client linked to parcels.")
        self.repo.delete(client.user if client.user is not None else client)
