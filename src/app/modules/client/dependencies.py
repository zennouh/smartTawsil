from typing import Annotated
from uuid import UUID

from fastapi import Depends

from app.core import NotFoundException
from app.core.authorization import (
    CLIENT_ROLE,
    CurrentUserDep,
    require_manager_or_owner,
)
from app.core.database import DbSession

from .model import ClientExp
from .repository import ClientExpRepo
from .services import ClientExpService


def get_client_expediteur_repository(db: DbSession) -> ClientExpRepo:
    return ClientExpRepo(db)


ClientExpRepositoryDep = Annotated[
    ClientExpRepo, Depends(get_client_expediteur_repository)
]


def get_accessible_client(
    client_id: UUID,
    repository: ClientExpRepositoryDep,
    current_user: CurrentUserDep,
) -> ClientExp:
    client = repository.get_client_expediteur_by_id(client_id)
    if client is None:
        raise NotFoundException(f"There is no client expediteur with this id: {client_id}")

    require_manager_or_owner(current_user, client.user_id, CLIENT_ROLE)
    return client


AccessibleClientDep = Annotated[ClientExp, Depends(get_accessible_client)]


def get_current_client(
    repository: ClientExpRepositoryDep,
    current_user: CurrentUserDep,
) -> ClientExp:
    if current_user.role != CLIENT_ROLE:
        from app.core import AccessDeniedException

        raise AccessDeniedException("Only client accounts have a client profile")

    client = repository.get_client_expediteur_by_user_id(current_user.id)
    if client is None:
        raise NotFoundException("Client profile not found")
    return client


CurrentClientDep = Annotated[ClientExp, Depends(get_current_client)]


def get_client_expediteur_service(
    repository: ClientExpRepositoryDep,
) -> ClientExpService:
    return ClientExpService(repository)


ClientExpServiceDep = Annotated[
    ClientExpService, Depends(get_client_expediteur_service)
]
