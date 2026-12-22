from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core import PrioriteEnum, StatutEnum
from app.core.authorization import MANAGER_ROLE, require_roles

from .dependencies import ColisServiceDep
from .schemas import ColisCreate, ColisUpdate

colis_router = APIRouter(
    prefix="/colis",
    tags=["colis"],
    # Parcel creation, assignment, and global search are operational actions.
    dependencies=[Depends(require_roles(MANAGER_ROLE))],
)


@colis_router.get("")
def get_all(
    service: ColisServiceDep,
    query: str | None = None,
    priorite: PrioriteEnum | None = None,
    statut: StatutEnum | None = None,
    order: Literal["asc", "desc"] = "asc",
    page: int = 1,
    page_size: int = 10,
):
    filters = {
        key: value
        for key, value in {"priorite": priorite, "statut": statut}.items()
        if value is not None
    }

    if query:
        return service.search_colis(query, filters, order, page, page_size)

    return service.get_all_colis(filters, order, page, page_size)


@colis_router.get("/{colis_id}")
def get_one(colis_id: UUID, service: ColisServiceDep):
    return service.get_colis_by_id(colis_id)


@colis_router.post("", status_code=status.HTTP_201_CREATED)
def create(colis_data: ColisCreate, service: ColisServiceDep):
    return service.create_colis(colis_data)


@colis_router.patch("/{colis_id}")
def update(
    colis_id: UUID,
    update_data: ColisUpdate,
    service: ColisServiceDep,
):
    return service.update_colis(colis_id, update_data)


@colis_router.delete("/{colis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(colis_id: UUID, service: ColisServiceDep):
    service.delete_colis(colis_id)
    return None
