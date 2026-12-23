from uuid import UUID

from app.core import NotFoundException
from app.core.pagination import PaginationResponse

from .repository import HistoriqueLivraisonRepo
from .schemas import HistoriqueLivraisonResponse


class HistoriqueLivraisonService:
    def __init__(self, repo: HistoriqueLivraisonRepo) -> None:
        self.repo = repo

    def get_all_historiques(
        self,
        *,
        colis_id: UUID | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[HistoriqueLivraisonResponse]:
        return self.repo.list_historiques(
            colis_id=colis_id,
            page=page,
            page_size=page_size,
        ).to_schema(HistoriqueLivraisonResponse)

    def get_historique_by_id(self, historique_id: UUID) -> HistoriqueLivraisonResponse:
        historique = self.repo.get_by_id(historique_id)
        if historique is None:
            raise NotFoundException(
                f"There is no historique de livraison with this id: {historique_id}"
            )
        return HistoriqueLivraisonResponse.model_validate(historique)
