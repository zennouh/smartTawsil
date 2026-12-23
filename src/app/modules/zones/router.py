from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.authorization import get_gestionnaire, get_gestionnaire_ou_client
from app.core.pagination import PaginationParamsDep, PaginationResponse

from .dependencies import ZoneServiceDep
from .schemas import ZoneCreate, ZoneResponse, ZoneUpdate

router = APIRouter(prefix="/zones", tags=["zones"])


@router.get(
    "",
    response_model=PaginationResponse[ZoneResponse],
    dependencies=[Depends(get_gestionnaire_ou_client)],
)
def lister_zones(
    service: ZoneServiceDep,
    pagination: PaginationParamsDep,
    query: str | None = None,
    order: Literal["asc", "desc"] = "asc",
):
    return service.lister(
        query=query,
        order=order,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@router.get(
    "/{zone_id}",
    response_model=ZoneResponse,
    dependencies=[Depends(get_gestionnaire_ou_client)],
)
def obtenir_zone(zone_id: UUID, service: ZoneServiceDep):
    return service.obtenir(zone_id)


@router.post(
    "",
    response_model=ZoneResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_gestionnaire)],
)
def creer_zone(data: ZoneCreate, service: ZoneServiceDep):
    return service.creer(data)


@router.patch(
    "/{zone_id}",
    response_model=ZoneResponse,
    dependencies=[Depends(get_gestionnaire)],
)
def modifier_zone(zone_id: UUID, data: ZoneUpdate, service: ZoneServiceDep):
    return service.modifier(zone_id, data)


@router.delete(
    "/{zone_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_gestionnaire)],
)
def supprimer_zone(zone_id: UUID, service: ZoneServiceDep):
    service.supprimer(zone_id)
