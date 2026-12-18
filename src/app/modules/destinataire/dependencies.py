from typing import Annotated

from fastapi import Depends

from app.core.database import DbSession

from .repository import DestinataireRepo
from .services import DestinataireService


def get_destinataire_repository(db: DbSession) -> DestinataireRepo:
    return DestinataireRepo(db)


DestinataireRepositoryDep = Annotated[
    DestinataireRepo, Depends(get_destinataire_repository)
]


def get_destinataire_service(
    repository: DestinataireRepositoryDep,
) -> DestinataireService:
    return DestinataireService(repository)


DestinataireServiceDep = Annotated[
    DestinataireService, Depends(get_destinataire_service)
]