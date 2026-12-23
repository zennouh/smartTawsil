from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.core import ConflictException, NotFoundException
from app.core.pagination import PaginationResponse

from .model import Zone
from .repository import ZoneRepo
from .schemas import ZoneCreate, ZoneResponse, ZoneUpdate


class ZoneService:
    def __init__(self, repo: ZoneRepo) -> None:
        self.repo = repo

    def _get_or_404(self, zone_id: UUID) -> Zone:
        zone = self.repo.get_by_id(zone_id)
        if zone is None:
            raise NotFoundException(f"There is no zone with this id: {zone_id}")
        return zone

    def create_zone(self, zone_data: ZoneCreate) -> ZoneResponse:
        try:
            zone = self.repo.create(zone_data.model_dump())
        except IntegrityError as exc:
            self.repo.rollback()
            raise ConflictException(
                "A zone with this name or code_postal already exists."
            ) from exc
        return ZoneResponse.model_validate(zone)

    def get_all_zones(
        self,
        *,
        query: str | None = None,
        order: str = "asc",
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[ZoneResponse]:
        result = self.repo.list_zones(
            query=query,
            order=order,
            page=page,
            page_size=page_size,
        )
        return result.to_schema(ZoneResponse)

    def get_zone_by_id(self, zone_id: UUID) -> ZoneResponse:
        return ZoneResponse.model_validate(self._get_or_404(zone_id))

    def update_zone(self, zone_id: UUID, zone_update: ZoneUpdate) -> ZoneResponse:
        zone = self._get_or_404(zone_id)
        try:
            updated = self.repo.update(zone, zone_update.model_dump(exclude_unset=True))
        except IntegrityError as exc:
            self.repo.rollback()
            raise ConflictException(
                "A zone with this name or code_postal already exists."
            ) from exc
        return ZoneResponse.model_validate(updated)

    def delete_zone(self, zone_id: UUID) -> None:
        zone = self._get_or_404(zone_id)
        if self.repo.has_livreurs(zone_id):
            raise ConflictException("Cannot delete a zone that still has delivery persons.")
        if self.repo.has_colis(zone_id):
            raise ConflictException("Cannot delete a zone that is linked to parcels.")
        self.repo.delete(zone)
