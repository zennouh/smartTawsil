from .models import Utilisateur
from .schemas import UtilisateurResponse


def to_response(utilisateur: Utilisateur) -> UtilisateurResponse:
    return UtilisateurResponse.model_validate(utilisateur)
