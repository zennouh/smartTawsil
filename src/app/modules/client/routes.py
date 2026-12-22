from uuid import UUID

from fastapi import APIRouter, status

from app.core.authorization import ManagerUserDep

from .dependencies import (
    AccessibleClientDep,
    ClientExpServiceDep,
    CurrentClientDep,
)
from .schemas import ClientExpCreate, ClientExpResponse, ClientExpUpdate

client_expediteur_router = APIRouter(
    prefix="/clients", tags=["clients"]
)
# for manager
@client_expediteur_router.get("")
def get_all(
    service: ClientExpServiceDep,
    _: ManagerUserDep,
    page: int = 1,
    page_size: int = 10,
):
    return service.get_all_client_expediteurs(page, page_size)


@client_expediteur_router.get("/me", response_model=ClientExpResponse)
def get_me(client: CurrentClientDep):
    """Return the profile belonging to the authenticated client."""
    return ClientExpResponse.model_validate(client)

# manager, owner wanna see its data
@client_expediteur_router.get("/{client_id}")
def get_one(
    client_id: UUID,
    service: ClientExpServiceDep,
    _: AccessibleClientDep,
):
    return service.get_client_expediteur_by_id(client_id)


# @client_expediteur_router.post("", status_code=status.HTTP_201_CREATED)
# def create(client_data: ClientExpCreate, service: ClientExpServiceDep):
#     return service.create_client_expediteur(client_data)

# owner
@client_expediteur_router.patch("/{client_id}")
def update(
    client_id: UUID,
    update_data: ClientExpUpdate,
    service: ClientExpServiceDep,
    _: AccessibleClientDep,
):
    return service.update_client_expediteur(client_id, update_data)


@client_expediteur_router.delete(
    "/{client_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete(
    client_id: UUID,
    service: ClientExpServiceDep,
    _: ManagerUserDep,
):
    service.delete_client_expediteur(client_id)
    return None
