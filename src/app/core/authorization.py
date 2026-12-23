from typing import Annotated
from uuid import UUID

from fastapi import Depends, Path
from fastapi.security import OAuth2PasswordBearer

from .database import DbSession
from .enums import RoleUtilisateur
from .exceptions import ForbiddenException, UnauthorizedException
from .security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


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
    if utilisateur.role != RoleUtilisateur.GESTIONNAIRE:
        raise ForbiddenException("Action réservée au gestionnaire")
    return utilisateur


def get_gestionnaire_ou_client(
    utilisateur: Annotated[object, Depends(get_utilisateur_connecte)],
):
    if utilisateur.role not in {RoleUtilisateur.GESTIONNAIRE, RoleUtilisateur.CLIENT}:
        raise ForbiddenException("Action réservée au gestionnaire ou au client")
    return utilisateur


def get_livreur_proprietaire(
    livreur_id: Annotated[UUID, Path()],
    utilisateur: Annotated[object, Depends(get_utilisateur_connecte)],
):
    if utilisateur.role != RoleUtilisateur.LIVREUR:
        raise ForbiddenException("Action réservée au livreur")
    if utilisateur.id_livreur != livreur_id:
        raise ForbiddenException("Vous ne pouvez accéder qu'à votre propre fiche livreur")
    return utilisateur


def get_client_proprietaire(
    client_id: Annotated[UUID, Path()],
    utilisateur: Annotated[object, Depends(get_utilisateur_connecte)],
):
    if utilisateur.role != RoleUtilisateur.CLIENT:
        raise ForbiddenException("Action réservée au client")
    if utilisateur.id_client_expediteur != client_id:
        raise ForbiddenException("Vous ne pouvez accéder qu'à votre propre fiche client")
    return utilisateur
