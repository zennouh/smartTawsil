from uuid import UUID

from fastapi import APIRouter

from app.core.pagination import PaginationParamsDep, PaginationResponse

from .dependencies import HistoriqueServiceDep
from .schemas import HistoriqueResponse

# Protected in main.py with dependencies=[Depends(get_gestionnaire)]
router = APIRouter(prefix="/historiques-livraisons", tags=["historiques"])


@router.get("", response_model=PaginationResponse[HistoriqueResponse])
def lister_historiques(
    service: HistoriqueServiceDep,
    pagination: PaginationParamsDep,
    colis_id: UUID | None = None,
):
    return service.lister(
        colis_id=colis_id,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@router.get("/{historique_id}", response_model=HistoriqueResponse)
def obtenir_historique(historique_id: UUID, service: HistoriqueServiceDep):
    return service.obtenir(historique_id)
