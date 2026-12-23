from typing import Literal
from uuid import UUID

from fastapi import APIRouter, status

from app.core import PrioriteEnum, StatutEnum
from app.core.authorization import ManagerUserDep
from app.core.pagination import PaginationParamsDep, PaginationResponse
from app.modules.colis.dependencies import ColisServiceDep
from app.modules.colis.schemas import ColisResponse, ColisSortField

from .dependencies import AccessibleClientDep, ClientExpServiceDep, CurrentClientDep
from .schemas import ClientExpResponse, ClientExpUpdate

client_expediteur_router = APIRouter(prefix="/clients", tags=["clients"])


@client_expediteur_router.get("", response_model=PaginationResponse[ClientExpResponse])
def get_all(
    service: ClientExpServiceDep,
    _: ManagerUserDep,
    pagination: PaginationParamsDep,
    query: str | None = None,
):
    return service.get_all_client_expediteurs(
        query=query,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@client_expediteur_router.get("/me", response_model=ClientExpResponse)
def get_me(client: CurrentClientDep):
    return ClientExpResponse.model_validate(client)


@client_expediteur_router.get("/{client_id}", response_model=ClientExpResponse)
def get_one(client: AccessibleClientDep):
    return ClientExpResponse.model_validate(client)


@client_expediteur_router.get(
    "/{client_id}/colis",
    response_model=PaginationResponse[ColisResponse],
)
def get_client_colis(
    client: AccessibleClientDep,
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
        client_id=client.id,
        statut=statut,
        priorite=priorite,
        zone_id=zone_id,
        ville=ville,
        sort_by=sort_by,
        order=order,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@client_expediteur_router.patch("/{client_id}", response_model=ClientExpResponse)
def update(
    update_data: ClientExpUpdate,
    client: AccessibleClientDep,
    service: ClientExpServiceDep,
):
    return service.update_client_expediteur(client, update_data)


@client_expediteur_router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(client_id: UUID, service: ClientExpServiceDep, _: ManagerUserDep):
    service.delete_client_expediteur(client_id)
