from uuid import UUID

from fastapi import APIRouter, Depends

from app.core.authorization import require_roles
from app.core.enum import UserRole
from app.core.pagination import PaginationParamsDep, PaginationResponse

from .dependencies import HistoriqueLivraisonServiceDep
from .schemas import HistoriqueLivraisonResponse

historique_livraison_router = APIRouter(
    prefix="/historiques-livraisons",
    tags=["historiques-livraisons"],
    dependencies=[Depends(require_roles(UserRole.MANAGER))],
)


@historique_livraison_router.get(
    "",
    response_model=PaginationResponse[HistoriqueLivraisonResponse],
)
def get_all(
    service: HistoriqueLivraisonServiceDep,
    pagination: PaginationParamsDep,
    colis_id: UUID | None = None,
):
    return service.get_all_historiques(
        colis_id=colis_id,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@historique_livraison_router.get(
    "/{historique_id}",
    response_model=HistoriqueLivraisonResponse,
)
def get_one(historique_id: UUID, service: HistoriqueLivraisonServiceDep):
    return service.get_historique_by_id(historique_id)
