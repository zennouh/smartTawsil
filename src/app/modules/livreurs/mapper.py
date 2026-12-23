from .models import Livreur
from .schemas import LivreurResponse


def to_response(livreur: Livreur) -> LivreurResponse:
    return LivreurResponse.model_validate(livreur)
