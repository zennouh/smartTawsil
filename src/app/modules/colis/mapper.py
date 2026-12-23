from .models import Colis
from .schemas import ColisResponse, EtapeSuiviResponse, SuiviColisResponse


def to_response(colis: Colis) -> ColisResponse:
    return ColisResponse.model_validate(colis)


def to_suivi_response(colis: Colis) -> SuiviColisResponse:
    etapes = sorted(colis.historiques, key=lambda h: h.date_changement)
    return SuiviColisResponse(
        numero_suivi=colis.numero_suivi,
        statut=colis.statut,
        priorite=colis.priorite,
        ville_destination=colis.ville_destination,
        date_creation=colis.date_creation,
        etapes=[EtapeSuiviResponse.model_validate(h) for h in etapes],
    )
