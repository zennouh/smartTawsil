from uuid import UUID

from fastapi import APIRouter, status

from .dependencies import HistoriqueLivraisonServiceDep
from .schemas import HistoriqueLivraisonCreate, HistoriqueLivraisonUpdate

historique_livraison_router = APIRouter(
    prefix="/historiques-livraisons", tags=["historiques-livraisons"]
)


@historique_livraison_router.get("/")
async def get_all(
    service: HistoriqueLivraisonServiceDep, page: int = 1, page_size: int = 10
):
    return {
        "message": "historiques de livraison got",
        "data": service.get_all_historiques(page, page_size),
    }


@historique_livraison_router.get("/{historique_id}")
async def get_one(historique_id: UUID, service: HistoriqueLivraisonServiceDep):
    return {
        "message": "historique de livraison here",
        "data": service.get_historique_by_id(historique_id),
    }


@historique_livraison_router.post("/", status_code=status.HTTP_201_CREATED)
async def create(
    data: HistoriqueLivraisonCreate, service: HistoriqueLivraisonServiceDep
):
    return {
        "message": "historique de livraison has been created!",
        "data": service.create_historique(data),
    }


@historique_livraison_router.patch("/{historique_id}")
async def update(
    historique_id: UUID,
    update_data: HistoriqueLivraisonUpdate,
    service: HistoriqueLivraisonServiceDep,
):
    return {
        "message": "historique de livraison updated",
        "data": service.update_historique(historique_id, update_data),
    }


@historique_livraison_router.delete(
    "/{historique_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete(historique_id: UUID, service: HistoriqueLivraisonServiceDep):
    service.delete_historique(historique_id)
    return None