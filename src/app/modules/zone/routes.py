from fastapi import APIRouter, status
from .schemas import  ZoneCreate, ZoneUpdate
from .dependencies import ZoneServiceDep
import uuid

zone_router = APIRouter(prefix="/zones", tags=["zones"])


@zone_router.get("/")
async def get_all(ser:ZoneServiceDep, page:int = 1, page_size:int = 10):
    zones = ser.get_all_zones(page, page_size)
    return {
        "message": "zones got",
        "data": zones
    }


@zone_router.get("/{zone_id}")
async def get_one(zone_id:uuid.UUID, ser: ZoneServiceDep):
    zone = ser.get_zone_by_id(zone_id)
    return {
        "message": "zone here",
        "data": zone,
    }


@zone_router.post("/", status_code=status.HTTP_201_CREATED)
async def create(zone_data : ZoneCreate, ser:ZoneServiceDep):
    zone = ser.create_zone(zone_data)
    return {
        "message": "zone has been created!",
        "data": zone
    }
    


@zone_router.patch("/{zone_id}")
async def update(zone_id:uuid.UUID, update_zone: ZoneUpdate, ser: ZoneServiceDep):
    zone = ser.update_zone(zone_id, update_zone)
    return {
        "message": "zone updated",
        "data": zone
    }


@zone_router.delete("/{zone_id}", status_code= status.HTTP_204_NO_CONTENT)
async def delete(zone_id:uuid.UUID, ser:ZoneServiceDep):
    ser.delete_zone(zone_id)
    return None
