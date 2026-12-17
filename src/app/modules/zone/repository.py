
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .model import Zone
from .schemas import ZoneCreate, ZoneUpdate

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


    def get_all_zones(self) -> list[Zone]:
        stmt = select(Zone).options(
            selectinload(Zone.livreurs),
            selectinload(Zone.colis),
        )
        self.db.commit()
        result = self.db.scalars(stmt).all()

        return list(result)


    def get_zone_by_id(self, zone_id: int) -> Zone | None:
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
