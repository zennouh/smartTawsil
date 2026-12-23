from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.authorization import get_gestionnaire, get_gestionnaire_ou_client
from app.core.pagination import PaginationParamsDep, PaginationResponse

from .dependencies import DestinataireServiceDep
from .schemas import DestinataireCreate, DestinataireResponse, DestinataireUpdate

router = APIRouter(prefix="/destinataires", tags=["destinataires"])


@router.get(
    "",
    response_model=PaginationResponse[DestinataireResponse],
    dependencies=[Depends(get_gestionnaire)],
)
def lister_destinataires(
    service: DestinataireServiceDep,
    pagination: PaginationParamsDep,
):
    return service.lister(page=pagination.page, page_size=pagination.page_size)


@router.get(
    "/{destinataire_id}",
    response_model=DestinataireResponse,
    dependencies=[Depends(get_gestionnaire)],
)
def obtenir_destinataire(destinataire_id: UUID, service: DestinataireServiceDep):
    return service.obtenir(destinataire_id)


@router.post(
    "",
    response_model=DestinataireResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_gestionnaire_ou_client)],
)
def creer_destinataire(data: DestinataireCreate, service: DestinataireServiceDep):
    return service.creer(data)


@router.patch(
    "/{destinataire_id}",
    response_model=DestinataireResponse,
    dependencies=[Depends(get_gestionnaire)],
)
def modifier_destinataire(
    destinataire_id: UUID,
    data: DestinataireUpdate,
    service: DestinataireServiceDep,
):
    return service.modifier(destinataire_id, data)


@router.delete(
    "/{destinataire_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_gestionnaire)],
)
def supprimer_destinataire(destinataire_id: UUID, service: DestinataireServiceDep):
    service.supprimer(destinataire_id)
