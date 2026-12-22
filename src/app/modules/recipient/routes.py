from uuid import UUID

from fastapi import APIRouter, status

from app.core.authorization import ManagerUserDep

from .dependencies import (
    AccessibleDestinataireDep,
    CurrentDestinataireDep,
    DestinataireServiceDep,
)
from .schemas import DestinataireCreate, DestinataireResponse, DestinataireUpdate

destinataire_router = APIRouter(prefix="/destinataires", tags=["destinataires"])

# manager
@destinataire_router.get("")
def get_all(
    service: DestinataireServiceDep,
    _: ManagerUserDep,
    page: int = 1,
    page_size: int = 10,
):
    return service.get_all_destinataires(page, page_size)


@destinataire_router.get("/me", response_model=DestinataireResponse)
def get_me(destinataire: CurrentDestinataireDep):
    return DestinataireResponse.model_validate(destinataire)

# owner
@destinataire_router.get("/{destinataire_id}")
def get_one(
    destinataire_id: UUID,
    service: DestinataireServiceDep,
    _: AccessibleDestinataireDep,
):
    return service.get_destinataire_by_id(destinataire_id)

# owner
@destinataire_router.patch("/{destinataire_id}")
def update(
    destinataire_id: UUID,
    update_data: DestinataireUpdate,
    service: DestinataireServiceDep,
    _: AccessibleDestinataireDep,
):
    return service.update_destinataire(destinataire_id, update_data)

# owner
@destinataire_router.delete(
    "/{destinataire_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete(
    destinataire_id: UUID,
    service: DestinataireServiceDep,
    _: ManagerUserDep,
):
    service.delete_destinataire(destinataire_id)
    return None
