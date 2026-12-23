from typing import Literal
from uuid import UUID

from fastapi import APIRouter, File, UploadFile, status

from app.core import PrioriteEnum, StatutEnum
from app.core.authorization import CurrentUserDep, ManagerUserDep
from app.core.pagination import PaginationParamsDep, PaginationResponse
from app.modules.historiquelivraison.schemas import HistoriqueLivraisonResponse

from .dependencies import ColisServiceDep
from .schemas import (
    AffectationLivreurRequest,
    ColisCreate,
    ColisResponse,
    ColisSortField,
    ColisUpdate,
    StatutTransitionRequest,
    SuiviColisResponse,
)

colis_router = APIRouter(prefix="/colis", tags=["colis"])
suivi_router = APIRouter(prefix="/suivi", tags=["suivi"])


@suivi_router.get("/{numero_suivi}", response_model=SuiviColisResponse)
def suivre_colis(numero_suivi: str, service: ColisServiceDep):
    return service.suivre(numero_suivi)


@colis_router.get("", response_model=PaginationResponse[ColisResponse])
def get_all(
    service: ColisServiceDep,
    pagination: PaginationParamsDep,
    _: ManagerUserDep,
    query: str | None = None,
    priorite: PrioriteEnum | None = None,
    statut: StatutEnum | None = None,
    zone_id: UUID | None = None,
    ville: str | None = None,
    livreur_id: UUID | None = None,
    sort_by: ColisSortField = "date_creation",
    order: Literal["asc", "desc"] = "asc",
):
    return service.get_all_colis(
        query=query,
        priorite=priorite,
        statut=statut,
        zone_id=zone_id,
        ville=ville,
        livreur_id=livreur_id,
        sort_by=sort_by,
        order=order,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@colis_router.get("/{colis_id}", response_model=ColisResponse)
def get_one(colis_id: UUID, service: ColisServiceDep, _: ManagerUserDep):
    return service.get_colis_by_id(colis_id)


@colis_router.get(
    "/{colis_id}/historique",
    response_model=list[HistoriqueLivraisonResponse],
)
def get_historique(colis_id: UUID, service: ColisServiceDep, _: ManagerUserDep):
    return service.get_historique(colis_id)


@colis_router.post("", response_model=ColisResponse, status_code=status.HTTP_201_CREATED)
def create(
    colis_data: ColisCreate,
    service: ColisServiceDep,
    current_user: CurrentUserDep,
):
    return service.create_colis(colis_data, current_user)


@colis_router.patch("/{colis_id}", response_model=ColisResponse)
def update(
    colis_id: UUID,
    update_data: ColisUpdate,
    service: ColisServiceDep,
    _: ManagerUserDep,
):
    return service.update_colis(colis_id, update_data)


@colis_router.post("/{colis_id}/affecter", response_model=ColisResponse)
def affecter_livreur(
    colis_id: UUID,
    data: AffectationLivreurRequest,
    service: ColisServiceDep,
    _: ManagerUserDep,
):
    return service.affecter_livreur(colis_id, data.id_livreur)


@colis_router.post("/{colis_id}/statut", response_model=ColisResponse)
def changer_statut(
    colis_id: UUID,
    data: StatutTransitionRequest,
    service: ColisServiceDep,
    current_user: CurrentUserDep,
):
    return service.changer_statut(colis_id, data, current_user)


@colis_router.post("/{colis_id}/preuve", response_model=ColisResponse)
async def deposer_preuve(
    colis_id: UUID,
    service: ColisServiceDep,
    current_user: CurrentUserDep,
    file: UploadFile = File(...),
):
    return await service.deposer_preuve(colis_id, file, current_user)


@colis_router.delete("/{colis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(colis_id: UUID, service: ColisServiceDep, _: ManagerUserDep):
    service.delete_colis(colis_id)
