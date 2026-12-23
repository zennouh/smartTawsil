from uuid import UUID

from fastapi import APIRouter, status

from app.core.pagination import PaginationParamsDep, PaginationResponse

from .dependencies import ClientServiceDep
from .schemas import ClientCreate, ClientResponse, ClientUpdate

# Protected in main.py with dependencies=[Depends(get_gestionnaire)]
router = APIRouter(prefix="/clients", tags=["clients"])


@router.get("", response_model=PaginationResponse[ClientResponse])
def lister_clients(
    service: ClientServiceDep,
    pagination: PaginationParamsDep,
    query: str | None = None,
):
    return service.lister(
        query=query,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@router.get("/{client_id}", response_model=ClientResponse)
def obtenir_client(client_id: UUID, service: ClientServiceDep):
    return service.obtenir(client_id)


@router.post("", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
def creer_client(data: ClientCreate, service: ClientServiceDep):
    return service.creer(data)


@router.patch("/{client_id}", response_model=ClientResponse)
def modifier_client(client_id: UUID, data: ClientUpdate, service: ClientServiceDep):
    return service.modifier(client_id, data)


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_client(client_id: UUID, service: ClientServiceDep):
    service.supprimer(client_id)
