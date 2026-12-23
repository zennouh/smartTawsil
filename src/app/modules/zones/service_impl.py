from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.core.pagination import PaginationResponse

from .exceptions import ZoneConflitException, ZoneIntrouvableException
from .mapper import to_response
from .models import Zone
from .repository import ZoneRepository
from .schemas import ZoneCreate, ZoneResponse, ZoneUpdate
from .service import ZoneService


class ZoneServiceImpl(ZoneService):
    def __init__(self, repo: ZoneRepository) -> None:
        self.repo = repo

    def _get_or_404(self, zone_id: UUID) -> Zone:
        zone = self.repo.get_by_id(zone_id)
        if zone is None:
            raise ZoneIntrouvableException(zone_id)
        return zone

    def creer(self, data: ZoneCreate) -> ZoneResponse:
        try:
            zone = self.repo.create(data.model_dump())
        except IntegrityError as exc:
            self.repo.rollback()
            raise ZoneConflitException() from exc
        return to_response(zone)

    def lister(
        self,
        *,
        query: str | None = None,
        order: str = "asc",
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[ZoneResponse]:
        return self.repo.list_zones(
            query=query,
            order=order,
            page=page,
            page_size=page_size,
        ).to_schema(ZoneResponse)

    def obtenir(self, zone_id: UUID) -> ZoneResponse:
        return to_response(self._get_or_404(zone_id))

    def modifier(self, zone_id: UUID, data: ZoneUpdate) -> ZoneResponse:
        zone = self._get_or_404(zone_id)
        try:
            updated = self.repo.update(zone, data.model_dump(exclude_unset=True))
        except IntegrityError as exc:
            self.repo.rollback()
            raise ZoneConflitException() from exc
        return to_response(updated)

    def supprimer(self, zone_id: UUID) -> None:
        zone = self._get_or_404(zone_id)
        if self.repo.a_des_livreurs(zone_id):
            raise ZoneConflitException("Impossible de supprimer une zone ayant des livreurs.")
        if self.repo.a_des_colis(zone_id):
            raise ZoneConflitException("Impossible de supprimer une zone liée à des colis.")
        self.repo.delete(zone)
