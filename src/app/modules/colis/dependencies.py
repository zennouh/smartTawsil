from typing import Annotated

from fastapi import Depends

from app.core.database import DbSession

from .repository import ColisRepo
from .services import ColisService


def get_colis_repository(db: DbSession) -> ColisRepo:
    return ColisRepo(db)


ColisRepositoryDep = Annotated[ColisRepo, Depends(get_colis_repository)]


def get_colis_service(repository: ColisRepositoryDep) -> ColisService:
    return ColisService(repository)


ColisServiceDep = Annotated[ColisService, Depends(get_colis_service)]
