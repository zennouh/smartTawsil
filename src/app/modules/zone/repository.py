
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .model import Zone
from .schemas import ZoneCreate, ZoneUpdate
from app.core.pagination import PaginationResponse, paginate

class ZoneRepo:
    
    db: Session
    
    def __init__(self, db: Session):
        self.db = db
        
    def create_zone(self, zone_data: ZoneCreate) -> Zone:
        zone = Zone(**zone_data.model_dump())

        self.db.add(zone)
        self.db.commit()
        self.db.refresh(zone)

        return zone




    def get_all_zones(self, page: int = 1, page_size: int = 10) -> PaginationResponse[Zone]:
        stmt = select(Zone).options(
            selectinload(Zone.livreurs),
            selectinload(Zone.colis),
        )
        
        paginated_result = paginate(self.db, stmt, page, page_size)
        return paginated_result


    def get_zone_by_id(self, zone_id: UUID) -> Zone | None:
        return self.db.get(Zone, zone_id)


    def update_zone(
        self,
        zone: Zone,
        zone_update: ZoneUpdate
    ) -> Zone:

        update_data = zone_update.model_dump(exclude_unset=True)

        for key, value in update_data.items():
            setattr(zone, key, value)

        self.db.commit()
        self.db.refresh(zone)

        return zone


    def delete_zone(self, zone: Zone) -> None:
        self.db.delete(zone)
        self.db.commit()
