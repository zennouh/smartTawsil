from typing import Annotated
from uuid import UUID

from fastapi import Depends, Path
from fastapi.security import OAuth2PasswordBearer

from .database import DbSession
from .enums import RoleUtilisateur
from .exceptions import ForbiddenException, UnauthorizedException
from .security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)

ROLE_HIERARCHY: dict[RoleUtilisateur, int] = {
    RoleUtilisateur.CLIENT: 1,
    RoleUtilisateur.LIVREUR: 2,
    RoleUtilisateur.GESTIONNAIRE: 3,
}


def has_role(role: RoleUtilisateur, minimum: RoleUtilisateur) -> bool:
    return ROLE_HIERARCHY[role] >= ROLE_HIERARCHY[minimum]


def get_utilisateur_connecte(
    db: DbSession,
    token: Annotated[str | None, Depends(oauth2_scheme)],
):
    """Verify bearer JWT and reload the account from DB on every request."""
    from app.modules.utilisateurs.models import Utilisateur

    if not token:
        raise UnauthorizedException("Jeton d'authentification manquant")

    payload = decode_access_token(token)
    if payload is None:
        raise UnauthorizedException("Jeton d'authentification invalide ou expiré")

    try:
        utilisateur_id = UUID(str(payload["sub"]))
    except (KeyError, TypeError, ValueError):
        raise UnauthorizedException("Jeton d'authentification invalide")

    utilisateur = db.get(Utilisateur, utilisateur_id)
    if utilisateur is None:
        raise UnauthorizedException("Le compte associé à ce jeton n'existe plus")

    return utilisateur


UtilisateurConnecteDep = Annotated[object, Depends(get_utilisateur_connecte)]


def get_gestionnaire(
    utilisateur: Annotated[object, Depends(get_utilisateur_connecte)],
):
    if not has_role(utilisateur.role, RoleUtilisateur.GESTIONNAIRE):
        raise ForbiddenException("Action réservée au gestionnaire")
    return utilisateur


def get_gestionnaire_ou_client(
    utilisateur: Annotated[object, Depends(get_utilisateur_connecte)],
):
    if not has_role(utilisateur.role, RoleUtilisateur.CLIENT):
        raise ForbiddenException("Action réservée au client, au livreur ou au gestionnaire")
    return utilisateur


def get_livreur_proprietaire(
    livreur_id: Annotated[UUID, Path()],
    utilisateur: Annotated[object, Depends(get_utilisateur_connecte)],
):
    if has_role(utilisateur.role, RoleUtilisateur.GESTIONNAIRE):
        return utilisateur
    if not has_role(utilisateur.role, RoleUtilisateur.LIVREUR):
        raise ForbiddenException("Action réservée au livreur")
    if utilisateur.id_livreur != livreur_id:
        raise ForbiddenException("Vous ne pouvez accéder qu'à votre propre fiche livreur")
    return utilisateur


def get_client_proprietaire(
    client_id: Annotated[UUID, Path()],
    db: DbSession,
    utilisateur: Annotated[object, Depends(get_utilisateur_connecte)],
):
    from app.modules.clients.models import ClientExpediteur

    if has_role(utilisateur.role, RoleUtilisateur.GESTIONNAIRE):
        return utilisateur
    if not has_role(utilisateur.role, RoleUtilisateur.CLIENT):
        raise ForbiddenException("Action réservée au client")
    client = db.get(ClientExpediteur, client_id)
    if client is None or client.id_utilisateur != utilisateur.id:
        raise ForbiddenException("Vous ne pouvez accéder qu'à votre propre fiche client")
    return utilisateur


def get_utilisateur_proprietaire(
    utilisateur_id: Annotated[UUID, Path()],
    utilisateur: Annotated[object, Depends(get_utilisateur_connecte)],
):
    if has_role(utilisateur.role, RoleUtilisateur.GESTIONNAIRE):
        return utilisateur
    if not has_role(utilisateur.role, RoleUtilisateur.CLIENT):
        raise ForbiddenException("Action réservée au client")
    if utilisateur.id != utilisateur_id:
        raise ForbiddenException("Vous ne pouvez accéder qu'à vos propres ressources")
    return utilisateur
