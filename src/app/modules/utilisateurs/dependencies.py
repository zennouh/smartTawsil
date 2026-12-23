from typing import Annotated

from fastapi import Depends

from app.core.database import DbSession
from app.modules.clients.dependencies import ClientServiceDep
from app.modules.destinataires.dependencies import DestinataireServiceDep
from app.modules.livreurs.dependencies import LivreurServiceDep

from .repository import UtilisateurRepository
from .service import UtilisateurService
from .service_impl import UtilisateurServiceImpl


def get_utilisateur_repository(db: DbSession) -> UtilisateurRepository:
    return UtilisateurRepository(db)


def get_utilisateur_service(
    repo: Annotated[UtilisateurRepository, Depends(get_utilisateur_repository)],
    livreur_service: LivreurServiceDep,
    client_service: ClientServiceDep,
    destinataire_service: DestinataireServiceDep,
) -> UtilisateurService:
    return UtilisateurServiceImpl(
        repo=repo,
        livreur_service=livreur_service,
        client_service=client_service,
        destinataire_service=destinataire_service,
    )


UtilisateurServiceDep = Annotated[UtilisateurService, Depends(get_utilisateur_service)]
