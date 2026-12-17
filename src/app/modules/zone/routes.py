from fastapi import APIRouter, status
from .schemas import ZoneResponse, ZoneCreate, ZoneUpdate
from .dependencies import ZoneServiceDep

zone_router = APIRouter(prefix="/zones", tags=["zones"])


@zone_router.get("/")
async def get_zones(ser:ZoneServiceDep):
    zones = ser.get_all_zones()
    return {
        "message": "zones got",
        "data": zones
    }


@zone_router.get("/{zone_id}")
async def get_zone(zone_id:int, ser: ZoneServiceDep):
    zone = ser.get_zone_by_id(zone_id)
    return {
        "message": "zone here",
        "data": zone,
    }


@zone_router.post("/", status_code=status.HTTP_201_CREATED)
async def get_zone(zone_data : ZoneCreate, ser:ZoneServiceDep):
    zone = ser.create_zone(zone_data)
    return {
        "message": "zone has been created!",
        "data": zone
    }
    


@zone_router.patch("/{zone_id}")
async def get_zone(zone_id:int, update_zone: ZoneUpdate, ser:ZoneServiceDep):
    zone = ser.update_zone(zone_id, update_zone)
    return {
        "message": "zone updated",
        "data": zone
    }


@zone_router.delete("/{zone_id}", status_code= status.HTTP_204_NO_CONTENT)
async def get_zone(zone_id:int, ser:ZoneServiceDep):
    ser.delete_zone(zone_id)
    return None
