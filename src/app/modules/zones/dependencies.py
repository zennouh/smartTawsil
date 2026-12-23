from typing import Annotated

from fastapi import Depends

from app.core.database import DbSession

from .repository import ZoneRepository
from .service import ZoneService
from .service_impl import ZoneServiceImpl


def get_zone_repository(db: DbSession) -> ZoneRepository:
    return ZoneRepository(db)


def get_zone_service(
    repo: Annotated[ZoneRepository, Depends(get_zone_repository)],
) -> ZoneService:
    return ZoneServiceImpl(repo)


ZoneServiceDep = Annotated[ZoneService, Depends(get_zone_service)]
