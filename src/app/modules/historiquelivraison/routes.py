from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.authorization import MANAGER_ROLE, require_roles

from .dependencies import HistoriqueLivraisonServiceDep
from .schemas import HistoriqueLivraisonCreate, HistoriqueLivraisonUpdate

historique_livraison_router = APIRouter(
    prefix="/historiques-livraisons",
    tags=["historiques-livraisons"],
    dependencies=[Depends(require_roles(MANAGER_ROLE))],
)


@historique_livraison_router.get("")
def get_all(
    service: HistoriqueLivraisonServiceDep, page: int = 1, page_size: int = 10
):
    return service.get_all_historiques(page, page_size)


@historique_livraison_router.get("/{historique_id}")
def get_one(historique_id: UUID, service: HistoriqueLivraisonServiceDep):
    return service.get_historique_by_id(historique_id)


@historique_livraison_router.post("", status_code=status.HTTP_201_CREATED)
def create(
    data: HistoriqueLivraisonCreate, service: HistoriqueLivraisonServiceDep
):
    return service.create_historique(data)


@historique_livraison_router.patch("/{historique_id}")
def update(
    historique_id: UUID,
    update_data: HistoriqueLivraisonUpdate,
    service: HistoriqueLivraisonServiceDep,
):
    return service.update_historique(historique_id, update_data)


@historique_livraison_router.delete(
    "/{historique_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete(historique_id: UUID, service: HistoriqueLivraisonServiceDep):
    service.delete_historique(historique_id)
    return None
