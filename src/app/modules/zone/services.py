
from app.core.pagination import PaginationResponse
from app.modules.zone.model import Zone

from .repository import ZoneRepo
from app.core import NotFoundException
from .schemas import ZoneCreate, ZoneResponse, ZoneUpdate

class ZoneService:
    
    repo: ZoneRepo
    def __init__(self, repo: ZoneRepo):
        self.repo = repo
    
    def create_zone(self, zone_data: ZoneCreate)-> ZoneResponse:
        zone = self.repo.create_zone(zone_data)
        response = ZoneResponse.model_validate(zone)
        return response


    def get_all_zones(self, page: int = 1, page_size: int = 10)-> PaginationResponse[ZoneResponse]:
        pagination_response: PaginationResponse[Zone] = self.repo.get_all_zones(page, page_size)
        zones_response = []
        for zone in pagination_response.data:
            zones_response.append( ZoneResponse.model_validate(zone))
        pagination_response.data = zones_response    
        return pagination_response


    def get_zone_by_id(self, zone_id: int):
        zone = self.repo.get_zone_by_id(zone_id)

        if zone is None:
            raise NotFoundException(
                f"There is no zone with this id: {zone_id}"
            )

        return zone


    def update_zone(
        self,
        zone_id: int,
        zone_update: ZoneUpdate
    )-> ZoneResponse:
        with self.repo.db.begin():
            zone = self.repo.get_zone_by_id(zone_id)

            if zone is None:
                raise NotFoundException(
                    f"There is no zone with this id: {zone_id}"
                )
            zone_response = self.repo.update_zone(zone, zone_update)    
            return ZoneResponse.model_validate(zone_response)


    def delete_zone(self, zone_id: int) -> None:
            zone = self.repo.get_zone_by_id(zone_id)

            if zone is None:
                raise NotFoundException(
                    f"There is no zone with this id: {zone_id}"
                )

            self.repo.delete_zone(zone)
