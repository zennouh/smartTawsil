from typing import Annotated
from uuid import UUID

from fastapi import Depends

from app.core import AccessDeniedException, NotFoundException
from app.core.authorization import (
    CurrentUserDep,
    DELIVERY_PERSON_ROLE,
    require_manager_or_owner,
)
from app.core.database import DbSession

from .model import Livreur
from .repository import LivreurRepo
from .services import LivreurService





def get_livreur_repository(
    db: DbSession
) -> LivreurRepo:
    return LivreurRepo(db)


LivreurRepositoryDep = Annotated[
    LivreurRepo,
    Depends(get_livreur_repository)
]


def get_accessible_livreur(
    livreur_id: UUID,
    repository: LivreurRepositoryDep,
    current_user: CurrentUserDep,
) -> Livreur:
    livreur = repository.get_livreur_by_id(livreur_id)
    if livreur is None:
        raise NotFoundException(f"There is no livreur with this id: {livreur_id}")

    require_manager_or_owner(current_user, livreur.user_id, DELIVERY_PERSON_ROLE)
    return livreur


AccessibleLivreurDep = Annotated[Livreur, Depends(get_accessible_livreur)]


def get_current_livreur(
    repository: LivreurRepositoryDep,
    current_user: CurrentUserDep,
) -> Livreur:
    if current_user.role != DELIVERY_PERSON_ROLE:
        raise AccessDeniedException("Only delivery accounts have a delivery profile")

    livreur = repository.get_livreur_by_user_id(current_user.id)
    if livreur is None:
        raise NotFoundException("Delivery profile not found")
    return livreur


CurrentLivreurDep = Annotated[Livreur, Depends(get_current_livreur)]


def get_livreur_service(
    repository:  LivreurRepositoryDep
) -> LivreurService:
    return LivreurService(repository)


LivreurServiceDep = Annotated[
    LivreurService,
    Depends(get_livreur_service)
]
