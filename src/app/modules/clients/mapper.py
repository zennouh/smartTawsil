from .models import ClientExpediteur
from .schemas import ClientResponse


def to_response(client: ClientExpediteur) -> ClientResponse:
    return ClientResponse.model_validate(client)
