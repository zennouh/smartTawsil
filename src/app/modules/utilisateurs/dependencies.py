from typing import Annotated

from fastapi import Depends

from app.core.database import DbSession
from app.modules.livreurs.dependencies import LivreurServiceDep

from .repository import UtilisateurRepository
from .service import UtilisateurService
from .service_impl import UtilisateurServiceImpl


def get_utilisateur_repository(db: DbSession) -> UtilisateurRepository:
    return UtilisateurRepository(db)


def get_utilisateur_service(
    repo: Annotated[UtilisateurRepository, Depends(get_utilisateur_repository)],
    livreur_service: LivreurServiceDep,
) -> UtilisateurService:
    return UtilisateurServiceImpl(
        repo=repo,
        livreur_service=livreur_service,
    )


UtilisateurServiceDep = Annotated[UtilisateurService, Depends(get_utilisateur_service)]
