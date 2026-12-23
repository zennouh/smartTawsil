from uuid import UUID

from app.core.pagination import PaginationResponse
from app.modules.zones.service import ZoneService

from .exceptions import LivreurConflitException, LivreurIntrouvableException
from .mapper import to_response
from .models import Livreur
from .repository import LivreurRepository
from .schemas import LivreurCreate, LivreurResponse, LivreurUpdate
from .service import LivreurService


class LivreurServiceImpl(LivreurService):
    def __init__(self, repo: LivreurRepository, zone_service: ZoneService) -> None:
        self.repo = repo
        self.zone_service = zone_service

    def _get_or_404(self, livreur_id: UUID) -> Livreur:
        livreur = self.repo.get_by_id(livreur_id)
        if livreur is None:
            raise LivreurIntrouvableException(livreur_id)
        return livreur

    def creer(self, data: LivreurCreate) -> LivreurResponse:
        # Cross-module check via ZoneService (raises 404 if zone does not exist).
        self.zone_service.obtenir(data.id_zone)
        return to_response(self.repo.create(data.model_dump()))

    def lister(
        self,
        *,
        query: str | None = None,
        zone_id: UUID | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[LivreurResponse]:
        return self.repo.list_livreurs(
            query=query,
            zone_id=zone_id,
            page=page,
            page_size=page_size,
        ).to_schema(LivreurResponse)

    def obtenir(self, livreur_id: UUID) -> LivreurResponse:
        return to_response(self._get_or_404(livreur_id))

    def modifier(self, livreur_id: UUID, data: LivreurUpdate) -> LivreurResponse:
        livreur = self._get_or_404(livreur_id)
        payload = data.model_dump(exclude_unset=True)
        if "id_zone" in payload and payload["id_zone"] is not None:
            new_zone_id = payload["id_zone"]
            if new_zone_id != livreur.id_zone:
                self.zone_service.obtenir(new_zone_id)
                if self.repo.compter_colis_non_livres(livreur.id) > 0:
                    raise LivreurConflitException(
                        "Impossible de changer la zone d'un livreur ayant des colis non livrés."
                    )
        return to_response(self.repo.update(livreur, payload))

    def supprimer(self, livreur_id: UUID) -> None:
        livreur = self._get_or_404(livreur_id)
        if livreur.compte is not None:
            raise LivreurConflitException(
                "Impossible de supprimer un livreur lié à un compte. Supprimez d'abord le compte."
            )
        if self.repo.a_des_colis(livreur_id):
            raise LivreurConflitException(
                "Impossible de supprimer un livreur lié à des colis."
            )
        self.repo.delete(livreur)

    def compter_colis_non_livres(self, livreur_id: UUID) -> int:
        self._get_or_404(livreur_id)
        return self.repo.compter_colis_non_livres(livreur_id)
