from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.authorization import require_roles
from app.core.enum import UserRole
from app.core.pagination import PaginationParamsDep, PaginationResponse

from .dependencies import ZoneServiceDep
from .schemas import ZoneCreate, ZoneResponse, ZoneUpdate

zone_router = APIRouter(
    prefix="/zones",
    tags=["zones"],
    dependencies=[Depends(require_roles(UserRole.MANAGER))],
)


@zone_router.get("", response_model=PaginationResponse[ZoneResponse])
def get_all(
    service: ZoneServiceDep,
    pagination: PaginationParamsDep,
    query: str | None = None,
    order: Literal["asc", "desc"] = "asc",
):
    return service.get_all_zones(
        query=query,
        order=order,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@zone_router.get("/{zone_id}", response_model=ZoneResponse)
def get_one(zone_id: UUID, service: ZoneServiceDep):
    return service.get_zone_by_id(zone_id)


@zone_router.post("", response_model=ZoneResponse, status_code=status.HTTP_201_CREATED)
def create(zone_data: ZoneCreate, service: ZoneServiceDep):
    return service.create_zone(zone_data)


@zone_router.patch("/{zone_id}", response_model=ZoneResponse)
def update(zone_id: UUID, update_data: ZoneUpdate, service: ZoneServiceDep):
    return service.update_zone(zone_id, update_data)


@zone_router.delete("/{zone_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(zone_id: UUID, service: ZoneServiceDep):
    service.delete_zone(zone_id)
