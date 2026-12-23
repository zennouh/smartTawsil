from typing import Literal
from uuid import UUID

from fastapi import APIRouter, status

from app.core import PrioriteEnum, StatutEnum
from app.core.authorization import ManagerUserDep
from app.core.pagination import PaginationParamsDep, PaginationResponse
from app.modules.colis.dependencies import ColisServiceDep
from app.modules.colis.schemas import ColisResponse, ColisSortField

from .dependencies import AccessibleLivreurDep, CurrentLivreurDep, LivreurServiceDep
from .schemas import LivreurResponse, LivreurUpdate

livreur_router = APIRouter(prefix="/livreurs", tags=["livreurs"])


@livreur_router.get("", response_model=PaginationResponse[LivreurResponse])
def get_all(
    service: LivreurServiceDep,
    _: ManagerUserDep,
    pagination: PaginationParamsDep,
    query: str | None = None,
):
    return service.get_all_livreurs(
        query=query,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@livreur_router.get("/me", response_model=LivreurResponse)
def get_me(livreur: CurrentLivreurDep):
    return LivreurResponse.model_validate(livreur)


@livreur_router.get("/{livreur_id}", response_model=LivreurResponse)
def get_one(livreur: AccessibleLivreurDep):
    return LivreurResponse.model_validate(livreur)


@livreur_router.get(
    "/{livreur_id}/colis",
    response_model=PaginationResponse[ColisResponse],
)
def get_livreur_colis(
    livreur: AccessibleLivreurDep,
    colis_service: ColisServiceDep,
    pagination: PaginationParamsDep,
    statut: StatutEnum | None = None,
    priorite: PrioriteEnum | None = None,
    zone_id: UUID | None = None,
    ville: str | None = None,
    sort_by: ColisSortField = "date_creation",
    order: Literal["asc", "desc"] = "desc",
):
    return colis_service.get_all_colis(
        livreur_id=livreur.id,
        statut=statut,
        priorite=priorite,
        zone_id=zone_id,
        ville=ville,
        sort_by=sort_by,
        order=order,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@livreur_router.patch("/{livreur_id}", response_model=LivreurResponse)
def update(
    update_data: LivreurUpdate,
    livreur: AccessibleLivreurDep,
    service: LivreurServiceDep,
):
    return service.update_livreur(livreur, update_data)


@livreur_router.delete("/{livreur_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(livreur_id: UUID, service: LivreurServiceDep, _: ManagerUserDep):
    service.delete_livreur(livreur_id)
