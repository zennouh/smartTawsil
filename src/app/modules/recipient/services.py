from uuid import UUID

from app.core import NotFoundException
from app.core.pagination import PaginationResponse

from .repository import DestinataireRepo
from .schemas import DestinataireCreate, DestinataireResponse, DestinataireUpdate


class DestinataireService:
    def __init__(self, repo: DestinataireRepo):
        self.repo = repo

    def create_destinataire(self, data: DestinataireCreate) -> DestinataireResponse:
        return DestinataireResponse.model_validate(self.repo.create_destinataire(data))

    def get_all_destinataires(
        self, page: int = 1, page_size: int = 10
    ) -> PaginationResponse[DestinataireResponse]:
        result = self.repo.get_all_destinataires(page, page_size)
        result.data = [
            DestinataireResponse.model_validate(destinataire)
            for destinataire in result.data
        ]
        return result

    def get_destinataire_by_id(self, destinataire_id: UUID) -> DestinataireResponse:
        destinataire = self.repo.get_destinataire_by_id(destinataire_id)
        if destinataire is None:
            raise NotFoundException(
                f"There is no destinataire with this id: {destinataire_id}"
            )
        return DestinataireResponse.model_validate(destinataire)

    def update_destinataire(
        self, destinataire_id: UUID, update_data: DestinataireUpdate
    ) -> DestinataireResponse:
        destinataire = self.repo.get_destinataire_by_id(destinataire_id)
        if destinataire is None:
            raise NotFoundException(
                f"There is no destinataire with this id: {destinataire_id}"
            )
        updated = self.repo.update_destinataire(destinataire, update_data)
        return DestinataireResponse.model_validate(updated)

    def delete_destinataire(self, destinataire_id: UUID) -> None:
        destinataire = self.repo.get_destinataire_by_id(destinataire_id)
        if destinataire is None:
            raise NotFoundException(
                f"There is no destinataire with this id: {destinataire_id}"
            )
        self.repo.delete_destinataire(destinataire)