from typing import Annotated

from fastapi import Depends

from app.core.database import DbSession

from .repository import HistoriqueRepository
from .service import HistoriqueService
from .service_impl import HistoriqueServiceImpl


def get_historique_repository(db: DbSession) -> HistoriqueRepository:
    return HistoriqueRepository(db)


def get_historique_service(
    repo: Annotated[HistoriqueRepository, Depends(get_historique_repository)],
) -> HistoriqueService:
    return HistoriqueServiceImpl(repo)


HistoriqueServiceDep = Annotated[HistoriqueService, Depends(get_historique_service)]
