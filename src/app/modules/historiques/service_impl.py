from uuid import UUID

from app.core.pagination import PaginationResponse

from .exceptions import HistoriqueIntrouvableException
from .mapper import to_response
from .repository import HistoriqueRepository
from .schemas import HistoriqueResponse
from .service import HistoriqueService


class HistoriqueServiceImpl(HistoriqueService):
    def __init__(self, repo: HistoriqueRepository) -> None:
        self.repo = repo

    def lister(
        self,
        *,
        colis_id: UUID | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[HistoriqueResponse]:
        return self.repo.list_historiques(
            colis_id=colis_id,
            page=page,
            page_size=page_size,
        ).to_schema(HistoriqueResponse)

    def obtenir(self, historique_id: UUID) -> HistoriqueResponse:
        historique = self.repo.get_by_id(historique_id)
        if historique is None:
            raise HistoriqueIntrouvableException(historique_id)
        return to_response(historique)

    def lister_par_colis(self, colis_id: UUID) -> list[HistoriqueResponse]:
        return [to_response(item) for item in self.repo.get_by_colis_id(colis_id)]
