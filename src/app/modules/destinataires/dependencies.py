from typing import Annotated

from fastapi import Depends

from app.core.database import DbSession

from .repository import DestinataireRepository
from .service import DestinataireService
from .service_impl import DestinataireServiceImpl


def get_destinataire_repository(db: DbSession) -> DestinataireRepository:
    return DestinataireRepository(db)


def get_destinataire_service(
    repo: Annotated[DestinataireRepository, Depends(get_destinataire_repository)],
) -> DestinataireService:
    return DestinataireServiceImpl(repo)


DestinataireServiceDep = Annotated[DestinataireService, Depends(get_destinataire_service)]
