from typing import Annotated
from fastapi import Depends

from app.core.database import DbSession
from .repository import ZoneRepo
from .services import ZoneService




def get_zone_repository(
    db: DbSession
) -> ZoneRepo:
    return ZoneRepo(db)


ZoneRepositoryDep = Annotated[
    ZoneRepo,
    Depends(get_zone_repository)
]


def get_zone_service(
    repository: ZoneRepositoryDep
) -> ZoneService:
    return ZoneService(repository)


ZoneServiceDep = Annotated[
    ZoneService,
    Depends(get_zone_service)
]