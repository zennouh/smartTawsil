from .models import Zone
from .schemas import ZoneResponse


def to_response(zone: Zone) -> ZoneResponse:
    return ZoneResponse.model_validate(zone)
