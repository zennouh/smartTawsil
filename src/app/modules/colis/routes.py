from uuid import UUID

from fastapi import APIRouter, status

from .dependencies import ColisServiceDep
from .schemas import ColisCreate, ColisUpdate

colis_router = APIRouter(prefix="/colis", tags=["colis"])


@colis_router.get("/")
async def get_all(service: ColisServiceDep, page: int = 1, page_size: int = 10):
    return {
        "message": "colis got",
        "data": service.get_all_colis(page, page_size),
    }


@colis_router.get("/{colis_id}")
async def get_one(colis_id: UUID, service: ColisServiceDep):
    return {"message": "colis here", "data": service.get_colis_by_id(colis_id)}


@colis_router.post("/", status_code=status.HTTP_201_CREATED)
async def create(colis_data: ColisCreate, service: ColisServiceDep):
    return {
        "message": "colis has been created!",
        "data": service.create_colis(colis_data),
    }


@colis_router.patch("/{colis_id}")
async def update(
    colis_id: UUID, update_data: ColisUpdate, service: ColisServiceDep
):
    return {
        "message": "colis updated",
        "data": service.update_colis(colis_id, update_data),
    }


@colis_router.delete("/{colis_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete(colis_id: UUID, service: ColisServiceDep):
    service.delete_colis(colis_id)
    return None