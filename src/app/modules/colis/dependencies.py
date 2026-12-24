from typing import Annotated

from fastapi import Depends

from app.core.database import DbSession
from app.modules.clients.dependencies import ClientServiceDep
from app.modules.destinataires.dependencies import DestinataireServiceDep
from app.modules.historiques.dependencies import HistoriqueServiceDep
from app.modules.livreurs.dependencies import LivreurServiceDep
from app.modules.utilisateurs.dependencies import UtilisateurServiceDep
from app.modules.zones.dependencies import ZoneServiceDep

from .repository import ColisRepository
from .service import ColisService
from .service_impl import ColisServiceImpl


def get_colis_repository(db: DbSession) -> ColisRepository:
    return ColisRepository(db)


def get_colis_service(
    repo: Annotated[ColisRepository, Depends(get_colis_repository)],
    client_service: ClientServiceDep,
    destinataire_service: DestinataireServiceDep,
    zone_service: ZoneServiceDep,
    livreur_service: LivreurServiceDep,
    historique_service: HistoriqueServiceDep,
    utilisateur_service: UtilisateurServiceDep,
) -> ColisService:
    return ColisServiceImpl(
        repo=repo,
        client_service=client_service,
        destinataire_service=destinataire_service,
        zone_service=zone_service,
        livreur_service=livreur_service,
        historique_service=historique_service,
        utilisateur_service=utilisateur_service,
    )


ColisServiceDep = Annotated[ColisService, Depends(get_colis_service)]
