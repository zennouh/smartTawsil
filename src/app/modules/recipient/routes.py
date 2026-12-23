from uuid import UUID

from fastapi import APIRouter, status

from app.core.authorization import ManagerUserDep
from app.core.pagination import PaginationParamsDep, PaginationResponse

from .dependencies import (
    AccessibleDestinataireDep,
    CurrentDestinataireDep,
    DestinataireServiceDep,
)
from .schemas import DestinataireResponse, DestinataireUpdate

destinataire_router = APIRouter(prefix="/destinataires", tags=["destinataires"])


@destinataire_router.get(
    "",
    response_model=PaginationResponse[DestinataireResponse],
)
def get_all(
    service: DestinataireServiceDep,
    _: ManagerUserDep,
    pagination: PaginationParamsDep,
):
    return service.get_all_destinataires(pagination.page, pagination.page_size)


@destinataire_router.get("/me", response_model=DestinataireResponse)
def get_me(destinataire: CurrentDestinataireDep):
    return DestinataireResponse.model_validate(destinataire)


@destinataire_router.get("/{destinataire_id}", response_model=DestinataireResponse)
def get_one(destinataire: AccessibleDestinataireDep):
    return DestinataireResponse.model_validate(destinataire)


@destinataire_router.patch("/{destinataire_id}", response_model=DestinataireResponse)
def update(
    update_data: DestinataireUpdate,
    destinataire: AccessibleDestinataireDep,
    service: DestinataireServiceDep,
):
    return service.update_destinataire(destinataire, update_data)


@destinataire_router.delete(
    "/{destinataire_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete(destinataire_id: UUID, service: DestinataireServiceDep, _: ManagerUserDep):
    service.delete_destinataire(destinataire_id)
