from fastapi import APIRouter, status

from .schemas import LivreurCreate, LivreurUpdate
from app.core.authorization import ManagerUserDep

from .dependencies import (
    AccessibleLivreurDep,
    CurrentLivreurDep,
    LivreurServiceDep,
)
from .schemas import LivreurResponse
import uuid

livreur_router = APIRouter(prefix="/livreurs", tags=["livreurs"])

# manager
@livreur_router.get("")
def get_all(ser: LivreurServiceDep, _: ManagerUserDep):
    return ser.get_all_livreurs()


@livreur_router.get("/me", response_model=LivreurResponse)
def get_me(livreur: CurrentLivreurDep):
    """Return the profile belonging to the authenticated delivery person."""
    return LivreurResponse.model_validate(livreur)

#owner
@livreur_router.get("/{livreur_id}")
def get_one(
    livreur_id: uuid.UUID,
    ser: LivreurServiceDep,
    _: AccessibleLivreurDep,
):
    return ser.get_livreur_by_id(livreur_id)

# #
# @livreur_router.post("", status_code=status.HTTP_201_CREATED)
# def create(livreur_data: LivreurCreate, ser: LivreurServiceDep):
#     return ser.create_livreur(livreur_data)
    


# owner
@livreur_router.patch("/{livreur_id}")
def update(
    livreur_id: uuid.UUID,
    update_data: LivreurUpdate,
    ser: LivreurServiceDep,
    _: AccessibleLivreurDep,
):
    return ser.update_livreur(livreur_id, update_data)


#owner
@livreur_router.delete("/{livreur_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(
    livreur_id: uuid.UUID,
    ser: LivreurServiceDep,
    _: ManagerUserDep,
):
    ser.delete_livreur(livreur_id)
    return None
