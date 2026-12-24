from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.authorization import UtilisateurConnecteDep, get_gestionnaire
from app.core.enums import RoleUtilisateur
from app.core.pagination import PaginationParamsDep, PaginationResponse

from .dependencies import UtilisateurServiceDep
from .mapper import to_response
from .schemas import (
    ChangerRoleRequest,
    PromouvoirLivreurRequest,
    TokenResponse,
    UtilisateurCreate,
    UtilisateurResponse,
)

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
)


@router.post("", response_model=UtilisateurResponse, status_code=status.HTTP_201_CREATED)
def creer_utilisateur(data: UtilisateurCreate, service: UtilisateurServiceDep):
    return service.creer(data)


@router.get(
    "",
    response_model=PaginationResponse[UtilisateurResponse],
    dependencies=[Depends(get_gestionnaire)],
)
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


@router.get(
    "/{utilisateur_id}",
    response_model=UtilisateurResponse,
    dependencies=[Depends(get_gestionnaire)],
)
def obtenir_utilisateur(utilisateur_id: UUID, service: UtilisateurServiceDep):
    return service.obtenir(utilisateur_id)


@router.post(
    "/{utilisateur_id}/promouvoir-livreur",
    response_model=UtilisateurResponse,
    dependencies=[Depends(get_gestionnaire)],
)
def promouvoir_livreur(
    utilisateur_id: UUID,
    data: PromouvoirLivreurRequest,
    service: UtilisateurServiceDep,
):
    return service.promouvoir_livreur(utilisateur_id, data.id_livreur)


# @router.patch(
#     "/{utilisateur_id}/role",
#     response_model=UtilisateurResponse,
#     dependencies=[Depends(get_gestionnaire)],
# )
# def changer_role_utilisateur(
#     # utilisateur_id: UUID,
#     data: ChangerRoleRequest,
#     service: UtilisateurServiceDep,
#     acteur: UtilisateurConnecteDep,
# ):
#     return service.changer_role(utilisateur_id, data, acteur.id)


@router.delete(
    "/{utilisateur_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_gestionnaire)],
)
def supprimer_utilisateur(
    utilisateur_id: UUID,
    service: UtilisateurServiceDep,
    acteur: UtilisateurConnecteDep,
):
    service.supprimer(utilisateur_id, acteur.id)
