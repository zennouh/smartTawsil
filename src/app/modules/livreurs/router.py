from uuid import UUID

from fastapi import APIRouter, status

from app.core.pagination import PaginationParamsDep, PaginationResponse

from .dependencies import LivreurServiceDep
from .schemas import LivreurCreate, LivreurResponse, LivreurUpdate

# Protected in main.py with dependencies=[Depends(get_gestionnaire)]
router = APIRouter(prefix="/livreurs", tags=["livreurs"])


@router.get("", response_model=PaginationResponse[LivreurResponse])
def lister_livreurs(
    service: LivreurServiceDep,
    pagination: PaginationParamsDep,
    query: str | None = None,
    zone_id: UUID | None = None,
):
    return service.lister(
        query=query,
        zone_id=zone_id,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@router.get("/{livreur_id}", response_model=LivreurResponse)
def obtenir_livreur(livreur_id: UUID, service: LivreurServiceDep):
    return service.obtenir(livreur_id)


@router.post("", response_model=LivreurResponse, status_code=status.HTTP_201_CREATED)
def creer_livreur(data: LivreurCreate, service: LivreurServiceDep):
    return service.creer(data)


@router.patch("/{livreur_id}", response_model=LivreurResponse)
def modifier_livreur(livreur_id: UUID, data: LivreurUpdate, service: LivreurServiceDep):
    return service.modifier(livreur_id, data)


@router.delete("/{livreur_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_livreur(livreur_id: UUID, service: LivreurServiceDep):
    service.supprimer(livreur_id)
