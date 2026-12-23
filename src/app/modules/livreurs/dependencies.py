from typing import Annotated

from fastapi import Depends

from app.core.database import DbSession
from app.modules.zones.dependencies import ZoneServiceDep

from .repository import LivreurRepository
from .service import LivreurService
from .service_impl import LivreurServiceImpl


def get_livreur_repository(db: DbSession) -> LivreurRepository:
    return LivreurRepository(db)


def get_livreur_service(
    repo: Annotated[LivreurRepository, Depends(get_livreur_repository)],
    zone_service: ZoneServiceDep,
) -> LivreurService:
    return LivreurServiceImpl(repo, zone_service)


LivreurServiceDep = Annotated[LivreurService, Depends(get_livreur_service)]
