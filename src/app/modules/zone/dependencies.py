from typing import Annotated
from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from .repository import ZoneRepo
from .services import ZoneService


DbSession = Annotated[Session, Depends(get_db)]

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