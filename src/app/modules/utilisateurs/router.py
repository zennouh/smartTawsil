from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.authorization import UtilisateurConnecteDep, get_gestionnaire
from app.core.enums import RoleUtilisateur
from app.core.pagination import PaginationParamsDep, PaginationResponse

from .dependencies import UtilisateurServiceDep
from .mapper import to_response
from .schemas import TokenResponse, UtilisateurCreate, UtilisateurResponse

auth_router = APIRouter(prefix="/auth", tags=["auth"])


@auth_router.post("/login", response_model=TokenResponse)
def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    service: UtilisateurServiceDep,
) -> TokenResponse:
    return service.login(form_data.username, form_data.password)


@auth_router.get("/me", response_model=UtilisateurResponse)
def me(utilisateur: UtilisateurConnecteDep) -> UtilisateurResponse:
    return to_response(utilisateur)


router = APIRouter(
    prefix="/utilisateurs",
    tags=["utilisateurs"],
    dependencies=[Depends(get_gestionnaire)],
)


@router.post("", response_model=UtilisateurResponse, status_code=status.HTTP_201_CREATED)
def creer_utilisateur(data: UtilisateurCreate, service: UtilisateurServiceDep):
    return service.creer(data)


@router.get("", response_model=PaginationResponse[UtilisateurResponse])
def lister_utilisateurs(
    service: UtilisateurServiceDep,
    pagination: PaginationParamsDep,
    role: RoleUtilisateur | None = None,
):
    return service.lister(
        role=role,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@router.get("/{utilisateur_id}", response_model=UtilisateurResponse)
def obtenir_utilisateur(utilisateur_id: UUID, service: UtilisateurServiceDep):
    return service.obtenir(utilisateur_id)


@router.delete("/{utilisateur_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_utilisateur(
    utilisateur_id: UUID,
    service: UtilisateurServiceDep,
    acteur: UtilisateurConnecteDep,
):
    service.supprimer(utilisateur_id, acteur.id)
