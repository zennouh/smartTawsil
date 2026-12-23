from typing import Annotated

from fastapi import Depends

from app.core.database import DbSession

from .repository import ClientRepository
from .service import ClientService
from .service_impl import ClientServiceImpl


def get_client_repository(db: DbSession) -> ClientRepository:
    return ClientRepository(db)


def get_client_service(
    repo: Annotated[ClientRepository, Depends(get_client_repository)],
) -> ClientService:
    return ClientServiceImpl(repo)


ClientServiceDep = Annotated[ClientService, Depends(get_client_service)]
