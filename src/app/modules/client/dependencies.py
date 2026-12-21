from typing import Annotated

from fastapi import Depends

from app.core.database import DbSession

from .repository import ClientExpRepo
from .services import ClientExpService


def get_client_expediteur_repository(db: DbSession) -> ClientExpRepo:
    return ClientExpRepo(db)


ClientExpRepositoryDep = Annotated[
    ClientExpRepo, Depends(get_client_expediteur_repository)
]


def get_client_expediteur_service(
    repository: ClientExpRepositoryDep,
) -> ClientExpService:
    return ClientExpService(repository)


ClientExpServiceDep = Annotated[
    ClientExpService, Depends(get_client_expediteur_service)
]