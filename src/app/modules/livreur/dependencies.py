from typing import Annotated
from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import DbSession
from .repository import LivreurRepo
from .services import LivreurService, LivreurService





def get_livreur_repository(
    db: DbSession
) -> LivreurRepo:
    return LivreurRepo(db)


LivreurRepositoryDep = Annotated[
    LivreurRepo,
    Depends(get_livreur_repository)
]


def get_livreur_service(
    repository:  LivreurRepositoryDep
) -> LivreurService:
    return LivreurService(repository)


LivreurServiceDep = Annotated[
    LivreurService,
    Depends(get_livreur_service)
]