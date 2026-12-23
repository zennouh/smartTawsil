from .models import Destinataire
from .schemas import DestinataireResponse


def to_response(destinataire: Destinataire) -> DestinataireResponse:
    return DestinataireResponse.model_validate(destinataire)
