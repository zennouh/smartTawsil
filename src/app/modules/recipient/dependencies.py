from typing import Annotated
from uuid import UUID

from fastapi import Depends

from app.core import AccessDeniedException, NotFoundException
from app.core.authorization import CurrentUserDep, require_manager_or_owner
from app.core.database import DbSession
from app.core.enum import UserRole

from .model import Destinataire
from .repository import DestinataireRepo
from .services import DestinataireService


def get_destinataire_repository(db: DbSession) -> DestinataireRepo:
    return DestinataireRepo(db)


DestinataireRepositoryDep = Annotated[
    DestinataireRepo, Depends(get_destinataire_repository)
]


def get_accessible_destinataire(
    destinataire_id: UUID,
    repository: DestinataireRepositoryDep,
    current_user: CurrentUserDep,
) -> Destinataire:
    destinataire = repository.get_by_id(destinataire_id)
    if destinataire is None:
        raise NotFoundException(
            f"There is no destinataire with this id: {destinataire_id}"
        )

    require_manager_or_owner(current_user, destinataire.user_id, UserRole.RECIPIENT)
    return destinataire


AccessibleDestinataireDep = Annotated[
    Destinataire, Depends(get_accessible_destinataire)
]


def get_current_destinataire(
    repository: DestinataireRepositoryDep,
    current_user: CurrentUserDep,
) -> Destinataire:
    if current_user.role != UserRole.RECIPIENT:
        raise AccessDeniedException("Only recipient accounts have a recipient profile")

    destinataire = repository.get_by_user_id(current_user.id)
    if destinataire is None:
        raise NotFoundException("Recipient profile not found")
    return destinataire


CurrentDestinataireDep = Annotated[Destinataire, Depends(get_current_destinataire)]


def get_destinataire_service(
    repository: DestinataireRepositoryDep,
) -> DestinataireService:
    return DestinataireService(repository)


DestinataireServiceDep = Annotated[
    DestinataireService, Depends(get_destinataire_service)
]
