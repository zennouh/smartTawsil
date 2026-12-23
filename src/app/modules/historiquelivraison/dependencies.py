from typing import Annotated

from fastapi import Depends

from app.core.database import DbSession

from .repository import HistoriqueLivraisonRepo
from .services import HistoriqueLivraisonService


def get_historique_livraison_repository(db: DbSession) -> HistoriqueLivraisonRepo:
    return HistoriqueLivraisonRepo(db)


HistoriqueLivraisonRepositoryDep = Annotated[
    HistoriqueLivraisonRepo, Depends(get_historique_livraison_repository)
]


def get_historique_livraison_service(
    repository: HistoriqueLivraisonRepositoryDep,
) -> HistoriqueLivraisonService:
    return HistoriqueLivraisonService(repository)


HistoriqueLivraisonServiceDep = Annotated[
    HistoriqueLivraisonService, Depends(get_historique_livraison_service)
]
