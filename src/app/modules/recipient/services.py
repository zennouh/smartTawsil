from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.core import ConflictException, NotFoundException
from app.core.pagination import PaginationResponse

from .model import Destinataire
from .repository import DestinataireRepo
from .schemas import DestinataireResponse, DestinataireUpdate


class DestinataireService:
    def __init__(self, repo: DestinataireRepo) -> None:
        self.repo = repo

    def get_all_destinataires(
        self,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[DestinataireResponse]:
        return self.repo.get_paginated(page, page_size).to_schema(DestinataireResponse)

    def update_destinataire(
        self,
        destinataire: Destinataire,
        update_data: DestinataireUpdate,
    ) -> DestinataireResponse:
        data = update_data.model_dump(exclude_unset=True)
        if "email" in data and data["email"] is not None:
            normalized_email = str(data["email"]).strip().lower()
            data["email"] = normalized_email
            if destinataire.user is not None:
                destinataire.user.email = normalized_email

        try:
            updated = self.repo.update(destinataire, data)
        except IntegrityError as exc:
            self.repo.rollback()
            raise ConflictException("Email is already in use.") from exc

        return DestinataireResponse.model_validate(updated)

    def delete_destinataire(self, destinataire_id: UUID) -> None:
        destinataire = self.repo.get_by_id(destinataire_id)
        if destinataire is None:
            raise NotFoundException(
                f"There is no destinataire with this id: {destinataire_id}"
            )
        if self.repo.has_colis(destinataire_id):
            raise ConflictException("Cannot delete a recipient linked to parcels.")
        self.repo.delete(
            destinataire.user if destinataire.user is not None else destinataire
        )
