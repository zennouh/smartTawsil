import uuid
from typing import Literal

from fastapi import APIRouter, Depends, status

from app.core.authorization import MANAGER_ROLE, require_roles

from .dependencies import ZoneServiceDep
from .schemas import ZoneCreate, ZoneUpdate

zone_router = APIRouter(
    prefix="/zones",
    tags=["zones"],
    # Zones are operational configuration, so every zone endpoint is a
    # manager action. Individual profile endpoints use owner checks instead.
    dependencies=[Depends(require_roles(MANAGER_ROLE))],
)


@zone_router.get("")
def get_all(
    service: ZoneServiceDep,
    query: str | None = None,
    order: Literal["asc", "desc"] = "asc",
    page: int = 1,
    page_size: int = 10,
):
    if query:
        return service.search_zones(query, order, page, page_size)

    return service.get_all_zones(page, page_size, order)


@zone_router.get("/{zone_id}")
def get_one(zone_id: uuid.UUID, service: ZoneServiceDep):
    return service.get_zone_by_id(zone_id)


@zone_router.post("", status_code=status.HTTP_201_CREATED)
def create(zone_data: ZoneCreate, service: ZoneServiceDep):
    return service.create_zone(zone_data)


@zone_router.patch("/{zone_id}")
def update(zone_id: uuid.UUID, update_data: ZoneUpdate, service: ZoneServiceDep):
    return service.update_zone(zone_id, update_data)


@zone_router.delete("/{zone_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(zone_id: uuid.UUID, service: ZoneServiceDep):
    service.delete_zone(zone_id)
    return None
