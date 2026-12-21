from uuid import UUID

from fastapi import APIRouter, status

from .dependencies import DestinataireServiceDep
from .schemas import DestinataireCreate, DestinataireUpdate

destinataire_router = APIRouter(prefix="/destinataires", tags=["destinataires"])

# manager
@destinataire_router.get("")
def get_all(
    service: DestinataireServiceDep, page: int = 1, page_size: int = 10
):
    return service.get_all_destinataires(page, page_size)

# owner
@destinataire_router.get("/{destinataire_id}")
def get_one(destinataire_id: UUID, service: DestinataireServiceDep):
    return service.get_destinataire_by_id(destinataire_id)


# @destinataire_router.post("", status_code=status.HTTP_201_CREATED)
# def create(data: DestinataireCreate, service: DestinataireServiceDep):
#     return service.create_destinataire(data)

# owner
@destinataire_router.patch("/{destinataire_id}")
def update(
    destinataire_id: UUID,
    update_data: DestinataireUpdate,
    service: DestinataireServiceDep,
):
    return service.update_destinataire(destinataire_id, update_data)

# owner
@destinataire_router.delete(
    "/{destinataire_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete(destinataire_id: UUID, service: DestinataireServiceDep):
    service.delete_destinataire(destinataire_id)
    return None
