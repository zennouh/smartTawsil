from uuid import UUID

from app.core import ConflictException, NotFoundException
from app.core.pagination import PaginationResponse

from .model import Livreur
from .repository import LivreurRepo
from .schemas import LivreurResponse, LivreurUpdate


class LivreurService:
    def __init__(self, repo: LivreurRepo) -> None:
        self.repo = repo

    def get_all_livreurs(
        self,
        *,
        query: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[LivreurResponse]:
        return self.repo.list_livreurs(
            query=query,
            page=page,
            page_size=page_size,
        ).to_schema(LivreurResponse)

    def update_livreur(
        self,
        livreur: Livreur,
        livreur_update: LivreurUpdate,
    ) -> LivreurResponse:
        data = livreur_update.model_dump(exclude_unset=True)
        if "zone_id" in data and data["zone_id"] is not None:
            new_zone_id = data["zone_id"]
            if new_zone_id != livreur.zone_id:
                if not self.repo.zone_exists(new_zone_id):
                    raise NotFoundException(
                        f"There is no zone with this id: {new_zone_id}"
                    )
                if self.repo.has_undelivered_colis(livreur.id):
                    raise ConflictException(
                        "Cannot change delivery person zone while they have undelivered parcels."
                    )

        updated = self.repo.update(livreur, data)
        return LivreurResponse.model_validate(updated)

    def delete_livreur(self, livreur_id: UUID) -> None:
        livreur = self.repo.get_by_id(livreur_id)
        if livreur is None:
            raise NotFoundException(f"There is no livreur with this id: {livreur_id}")
        if self.repo.has_colis(livreur_id):
            raise ConflictException("Cannot delete a delivery person linked to parcels.")
        self.repo.delete(livreur.user if livreur.user is not None else livreur)
