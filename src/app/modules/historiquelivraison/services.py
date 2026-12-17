from uuid import UUID

from app.core import NotFoundException
from app.core.pagination import PaginationResponse

from .repository import HistoriqueLivraisonRepo
from .schemas import (
    HistoriqueLivraisonCreate,
    HistoriqueLivraisonResponse,
    HistoriqueLivraisonUpdate,
)


class HistoriqueLivraisonService:
    def __init__(self, repo: HistoriqueLivraisonRepo):
        self.repo = repo

    def create_historique(
        self, data: HistoriqueLivraisonCreate
    ) -> HistoriqueLivraisonResponse:
        return HistoriqueLivraisonResponse.model_validate(
            self.repo.create_historique(data)
        )

    def get_all_historiques(
        self, page: int = 1, page_size: int = 10
    ) -> PaginationResponse[HistoriqueLivraisonResponse]:
        result = self.repo.get_all_historiques(page, page_size)
        result.data = [
            HistoriqueLivraisonResponse.model_validate(historique)
            for historique in result.data
        ]
        return result

    def get_historique_by_id(self, historique_id: UUID) -> HistoriqueLivraisonResponse:
        historique = self.repo.get_historique_by_id(historique_id)
        if historique is None:
            raise NotFoundException(
                f"There is no historique de livraison with this id: {historique_id}"
            )
        return HistoriqueLivraisonResponse.model_validate(historique)

    def update_historique(
        self, historique_id: UUID, update_data: HistoriqueLivraisonUpdate
    ) -> HistoriqueLivraisonResponse:
        historique = self.repo.get_historique_by_id(historique_id)
        if historique is None:
            raise NotFoundException(
                f"There is no historique de livraison with this id: {historique_id}"
            )
        return HistoriqueLivraisonResponse.model_validate(
            self.repo.update_historique(historique, update_data)
        )

    def delete_historique(self, historique_id: UUID) -> None:
        historique = self.repo.get_historique_by_id(historique_id)
        if historique is None:
            raise NotFoundException(
                f"There is no historique de livraison with this id: {historique_id}"
            )
        self.repo.delete_historique(historique)