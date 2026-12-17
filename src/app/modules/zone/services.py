
from .repository import ZoneRepo
from app.core import NotFoundException
from .schemas import ZoneCreate, ZoneUpdate

class ZoneService:
    
    repo: ZoneRepo
    def __init__(self, repo: ZoneRepo):
        self.repo = repo
    
    def create_zone(self, zone_data: ZoneCreate):
            return self.repo.create_zone(zone_data)


    def get_all_zones(self):
        return self.repo.get_all_zones()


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
    ):
        with self.repo.db.begin():
            zone = self.repo.get_zone_by_id(zone_id)

            if zone is None:
                raise NotFoundException(
                    f"There is no zone with this id: {zone_id}"
                )

            return self.repo.update_zone(zone, zone_update)


    def delete_zone(self, zone_id: int) -> None:
            zone = self.repo.get_zone_by_id(zone_id)

            if zone is None:
                raise NotFoundException(
                    f"There is no zone with this id: {zone_id}"
                )

            self.repo.delete_zone(zone)
