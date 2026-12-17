from fastapi import APIRouter, status

from .schemas import LivreurCreate, LivreurUpdate
from .dependencies import LivreurServiceDep
import uuid

livreur_router = APIRouter(prefix="/livreurs", tags=["livreurs"])


@livreur_router.get("/")
async def get_all(ser:LivreurServiceDep):
    livreurs = ser.get_all_livreurs()
    return {
        "message": "livreurs got",
        "data": livreurs
    }


@livreur_router.get("/{livreur_id}")
async def get_one(livreur_id:uuid.UUID, ser: LivreurServiceDep):
    livreur = ser.get_livreur_by_id(livreur_id)
    return {
        "message": "livreur here",
        "data": livreur,
    }


@livreur_router.post("/", status_code=status.HTTP_201_CREATED)
async def create(livreur_data : LivreurCreate, ser:LivreurServiceDep):
    livreur = ser.create_livreur(livreur_data)
    return {
        "message": "livreur has been created!",
        "data": livreur
    }
    



@livreur_router.patch("/{livreur_id}")
async def update(livreur_id:uuid.UUID, update_zone: LivreurUpdate, ser:LivreurServiceDep):
    zone = ser.update_livreur(livreur_id, update_zone)
    return {
        "message": "livreur updated",
        "data": zone
    }



@livreur_router.delete("/{livreur_id}", status_code= status.HTTP_204_NO_CONTENT)
async def delete(livreur_id:uuid.UUID, ser:LivreurServiceDep):
    ser.delete_livreur(livreur_id)
    return None
