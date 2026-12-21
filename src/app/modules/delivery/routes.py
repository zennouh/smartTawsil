from fastapi import APIRouter, status

from .schemas import LivreurCreate, LivreurUpdate
from .dependencies import LivreurServiceDep
import uuid

livreur_router = APIRouter(prefix="/livreurs", tags=["livreurs"])

# manager
@livreur_router.get("")
def get_all(ser: LivreurServiceDep):
    return ser.get_all_livreurs()

#owner
@livreur_router.get("/{livreur_id}")
def get_one(livreur_id: uuid.UUID, ser: LivreurServiceDep):
    return ser.get_livreur_by_id(livreur_id)

# #
# @livreur_router.post("", status_code=status.HTTP_201_CREATED)
# def create(livreur_data: LivreurCreate, ser: LivreurServiceDep):
#     return ser.create_livreur(livreur_data)
    


# owner
@livreur_router.patch("/{livreur_id}")
def update(livreur_id: uuid.UUID, update_data: LivreurUpdate, ser: LivreurServiceDep):
    return ser.update_livreur(livreur_id, update_data)


#owner
@livreur_router.delete("/{livreur_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(livreur_id: uuid.UUID, ser: LivreurServiceDep):
    ser.delete_livreur(livreur_id)
    return None
