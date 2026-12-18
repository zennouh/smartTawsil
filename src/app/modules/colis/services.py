from uuid import UUID

from app.core import NotFoundException
from app.core.pagination import PaginationResponse

from .repository import ColisRepo
from .schemas import ColisCreate, ColisResponse, ColisUpdate


class ColisService:
    def __init__(self, repo: ColisRepo):
        self.repo = repo

    def create_colis(self, colis_data: ColisCreate) -> ColisResponse:
        return ColisResponse.model_validate(self.repo.create_colis(colis_data))

    def search_colis(self, query: str, filter: dict,order: str = "asc", page: int = 1, page_size: int = 10) -> PaginationResponse[ColisResponse]:
        result = self.repo.search_colis(query, filter, order, page, page_size)
        result.data = [ColisResponse.model_validate(colis) for colis in result.data]
        return result

    def get_all_colis(
        self, filter: dict, order: str = "asc", page: int = 1, page_size: int = 10
    ) -> PaginationResponse[ColisResponse]:
        result = self.repo.get_all_colis(filter, order, page, page_size)
        result.data = [ColisResponse.model_validate(colis) for colis in result.data]
        return result

    def get_colis_by_id(self, colis_id: UUID) -> ColisResponse:
        colis = self.repo.get_colis_by_id(colis_id)
        if colis is None:
            raise NotFoundException(f"There is no colis with this id: {colis_id}")
        return ColisResponse.model_validate(colis)

    def update_colis(self, colis_id: UUID, colis_update: ColisUpdate) -> ColisResponse:
        colis = self.repo.get_colis_by_id(colis_id)
        if colis is None:
            raise NotFoundException(f"There is no colis with this id: {colis_id}")
        return ColisResponse.model_validate(self.repo.update_colis(colis, colis_update))

    def delete_colis(self, colis_id: UUID) -> None:
        colis = self.repo.get_colis_by_id(colis_id)
        if colis is None:
            raise NotFoundException(f"There is no colis with this id: {colis_id}")
        self.repo.delete_colis(colis)