from uuid import UUID

from fastapi import APIRouter, status

from .dependencies import DestinataireServiceDep
from .schemas import DestinataireCreate, DestinataireUpdate

destinataire_router = APIRouter(prefix="/destinataires", tags=["destinataires"])


@destinataire_router.get("/")
async def get_all(
    service: DestinataireServiceDep, page: int = 1, page_size: int = 10
):
    return {
        "message": "destinataires got",
        "data": service.get_all_destinataires(page, page_size),
    }


@destinataire_router.get("/{destinataire_id}")
async def get_one(destinataire_id: UUID, service: DestinataireServiceDep):
    return {
        "message": "destinataire here",
        "data": service.get_destinataire_by_id(destinataire_id),
    }


@destinataire_router.post("/", status_code=status.HTTP_201_CREATED)
async def create(data: DestinataireCreate, service: DestinataireServiceDep):
    return {
        "message": "destinataire has been created!",
        "data": service.create_destinataire(data),
    }


@destinataire_router.patch("/{destinataire_id}")
async def update(
    destinataire_id: UUID,
    update_data: DestinataireUpdate,
    service: DestinataireServiceDep,
):
    return {
        "message": "destinataire updated",
        "data": service.update_destinataire(destinataire_id, update_data),
    }


@destinataire_router.delete(
    "/{destinataire_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete(destinataire_id: UUID, service: DestinataireServiceDep):
    service.delete_destinataire(destinataire_id)
    return None