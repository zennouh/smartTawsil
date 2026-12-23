from .models import HistoriqueLivraison
from .schemas import HistoriqueResponse


def to_response(historique: HistoriqueLivraison) -> HistoriqueResponse:
    return HistoriqueResponse.model_validate(historique)
