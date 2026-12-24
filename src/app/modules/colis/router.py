from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile, status

from app.core.authorization import (
    UtilisateurConnecteDep,
    get_client_proprietaire,
    get_gestionnaire_ou_client,
    get_livreur_proprietaire,
    get_utilisateur_proprietaire,
)
from app.core.enums import PrioriteColis, StatutColis
from app.core.pagination import PaginationParamsDep, PaginationResponse
from app.modules.historiques.schemas import HistoriqueResponse

from .dependencies import ColisServiceDep
from .schemas import (
    AffectationRequest,
    ChangementStatutRequest,
    ColisCreate,
    ColisResponse,
    ColisSortField,
    ColisUpdate,
    ParticipantRole,
    SuiviColisResponse,
)

# 1) Public tracking router (no auth, no comments)
suivi_router = APIRouter(prefix="/suivi", tags=["suivi"])


@suivi_router.get("/{numero_suivi}", response_model=SuiviColisResponse)
def suivre_colis(numero_suivi: str, service: ColisServiceDep):
    return service.suivre(numero_suivi)


# 2) Authenticated user parcel routes (CLIENT, LIVREUR, GESTIONNAIRE via hierarchy)
user_colis_router = APIRouter(
    prefix="/colis",
    tags=["colis"],
    dependencies=[Depends(get_gestionnaire_ou_client)],
)


@user_colis_router.post("", response_model=ColisResponse, status_code=status.HTTP_201_CREATED)
def creer_colis_utilisateur(
    data: ColisCreate,
    service: ColisServiceDep,
    utilisateur: UtilisateurConnecteDep,
):
    return service.creer_pour_utilisateur(utilisateur.id, data)


@user_colis_router.get("/mes-colis", response_model=PaginationResponse[ColisResponse])
def lister_mes_colis(
    service: ColisServiceDep,
    utilisateur: UtilisateurConnecteDep,
    pagination: PaginationParamsDep,
    role: ParticipantRole = "all",
    statut: StatutColis | None = None,
    priorite: PrioriteColis | None = None,
    zone_id: UUID | None = None,
    ville: str | None = None,
    sort_by: ColisSortField = "date_creation",
    order: Literal["asc", "desc"] = "desc",
):
    return service.lister_pour_utilisateur(
        utilisateur.id,
        role=role,
        statut=statut,
        priorite=priorite,
        zone_id=zone_id,
        ville=ville,
        sort_by=sort_by,
        order=order,
        page=pagination.page,
        page_size=pagination.page_size,
    )


utilisateur_colis_router = APIRouter(
    prefix="/utilisateurs/{utilisateur_id}/colis",
    tags=["utilisateurs - colis"],
)


@utilisateur_colis_router.post("", response_model=ColisResponse, status_code=status.HTTP_201_CREATED)
def creer_colis_pour_utilisateur(
    utilisateur_id: UUID,
    data: ColisCreate,
    service: ColisServiceDep,
    _: Annotated[object, Depends(get_utilisateur_proprietaire)],
):
    return service.creer_pour_utilisateur(utilisateur_id, data)


@utilisateur_colis_router.get("", response_model=PaginationResponse[ColisResponse])
def lister_colis_utilisateur(
    utilisateur_id: UUID,
    service: ColisServiceDep,
    pagination: PaginationParamsDep,
    _: Annotated[object, Depends(get_utilisateur_proprietaire)],
    role: ParticipantRole = "all",
    statut: StatutColis | None = None,
    priorite: PrioriteColis | None = None,
    zone_id: UUID | None = None,
    ville: str | None = None,
    sort_by: ColisSortField = "date_creation",
    order: Literal["asc", "desc"] = "desc",
):
    return service.lister_pour_utilisateur(
        utilisateur_id,
        role=role,
        statut=statut,
        priorite=priorite,
        zone_id=zone_id,
        ville=ville,
        sort_by=sort_by,
        order=order,
        page=pagination.page,
        page_size=pagination.page_size,
    )


# 3) Client router (rule: own profile via get_client_proprietaire)
# client_router = APIRouter(
#     prefix="/clients/{client_id}/colis",
#     tags=["clients - colis"],
# )


# @client_router.post("", response_model=ColisResponse, status_code=status.HTTP_201_CREATED)
# def creer_colis_client(
#     client_id: UUID,
#     data: ColisCreate,
#     service: ColisServiceDep,
#     _: Annotated[object, Depends(get_client_proprietaire)],
# ):
#     return service.creer_pour_client(client_id, data)


# @client_router.get("", response_model=PaginationResponse[ColisResponse])
# def lister_colis_client(
#     client_id: UUID,
#     service: ColisServiceDep,
#     pagination: PaginationParamsDep,
#     _: Annotated[object, Depends(get_client_proprietaire)],
#     role: ParticipantRole = "all",
#     statut: StatutColis | None = None,
#     priorite: PrioriteColis | None = None,
#     zone_id: UUID | None = None,
#     ville: str | None = None,
#     sort_by: ColisSortField = "date_creation",
#     order: Literal["asc", "desc"] = "desc",
# ):
#     return service.lister_pour_client(
#         client_id,
#         role=role,
#         statut=statut,
#         priorite=priorite,
#         zone_id=zone_id,
#         ville=ville,
#         sort_by=sort_by,
#         order=order,
#         page=pagination.page,
#         page_size=pagination.page_size,
#     )


# 3) Livreur router (rule: own profile via get_livreur_proprietaire)
livreur_router = APIRouter(
    prefix="/livreurs/{livreur_id}/colis",
    tags=["livreurs - colis"],
)


@livreur_router.get("/disponibles", response_model=PaginationResponse[ColisResponse])
def lister_colis_disponibles_livreur(
    livreur_id: UUID,
    service: ColisServiceDep,
    pagination: PaginationParamsDep,
    _: Annotated[object, Depends(get_livreur_proprietaire)],
    priorite: PrioriteColis | None = None,
    ville: str | None = None,
    sort_by: ColisSortField = "date_creation",
    order: Literal["asc", "desc"] = "desc",
):
    return service.lister_disponibles_pour_livreur(
        livreur_id,
        priorite=priorite,
        ville=ville,
        sort_by=sort_by,
        order=order,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@livreur_router.get("", response_model=PaginationResponse[ColisResponse])
def lister_colis_livreur(
    livreur_id: UUID,
    service: ColisServiceDep,
    pagination: PaginationParamsDep,
    _: Annotated[object, Depends(get_livreur_proprietaire)],
    statut: StatutColis | None = None,
    priorite: PrioriteColis | None = None,
    zone_id: UUID | None = None,
    ville: str | None = None,
    sort_by: ColisSortField = "date_creation",
    order: Literal["asc", "desc"] = "desc",
):
    return service.lister_pour_livreur(
        livreur_id,
        statut=statut,
        priorite=priorite,
        zone_id=zone_id,
        ville=ville,
        sort_by=sort_by,
        order=order,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@livreur_router.post("/{colis_id}/statut", response_model=ColisResponse)
def changer_statut_colis(
    livreur_id: UUID,
    colis_id: UUID,
    data: ChangementStatutRequest,
    service: ColisServiceDep,
    _: Annotated[object, Depends(get_livreur_proprietaire)],
):
    return service.changer_statut(livreur_id, colis_id, data)


@livreur_router.post("/{colis_id}/preuve", response_model=ColisResponse)
async def deposer_preuve_colis(
    livreur_id: UUID,
    colis_id: UUID,
    service: ColisServiceDep,
    _: Annotated[object, Depends(get_livreur_proprietaire)],
    file: UploadFile = File(...),
):
    return await service.deposer_preuve(livreur_id, colis_id, file)


# 4) Manager router (protected in main.py with dependencies=[Depends(get_gestionnaire)])
gestion_router = APIRouter(prefix="/colis", tags=["colis"])


@gestion_router.get("", response_model=PaginationResponse[ColisResponse])
def lister_colis(
    service: ColisServiceDep,
    pagination: PaginationParamsDep,
    query: str | None = None,
    statut: StatutColis | None = None,
    priorite: PrioriteColis | None = None,
    zone_id: UUID | None = None,
    ville: str | None = None,
    livreur_id: UUID | None = None,
    sort_by: ColisSortField = "date_creation",
    order: Literal["asc", "desc"] = "asc",
):
    return service.lister(
        query=query,
        statut=statut,
        priorite=priorite,
        zone_id=zone_id,
        ville=ville,
        livreur_id=livreur_id,
        sort_by=sort_by,
        order=order,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@gestion_router.get("/{colis_id}", response_model=ColisResponse)
def obtenir_colis(colis_id: UUID, service: ColisServiceDep):
    return service.obtenir(colis_id)


@gestion_router.get("/{colis_id}/historique", response_model=list[HistoriqueResponse])
def obtenir_historique_colis(colis_id: UUID, service: ColisServiceDep):
    return service.historique(colis_id)


@gestion_router.patch("/{colis_id}", response_model=ColisResponse)
def modifier_colis(colis_id: UUID, data: ColisUpdate, service: ColisServiceDep):
    return service.modifier(colis_id, data)


@gestion_router.post("/{colis_id}/affecter", response_model=ColisResponse)
def affecter_livreur(
    colis_id: UUID,
    data: AffectationRequest,
    service: ColisServiceDep,
):
    return service.affecter_livreur(colis_id, data.id_livreur)


@gestion_router.delete("/{colis_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_colis(colis_id: UUID, service: ColisServiceDep):
    service.supprimer(colis_id)
