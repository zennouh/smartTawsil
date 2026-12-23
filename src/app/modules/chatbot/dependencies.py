from typing import Annotated

from fastapi import Depends

from app.core.config import settings
from app.modules.colis.dependencies import ColisServiceDep

from .client_ia import ClientIA, GroqClientIA
from .services import ChatbotService


def get_client_ia() -> ClientIA:
    return GroqClientIA(
        api_key=settings.GROQ_API_KEY,
        model=settings.GROQ_MODEL,
        timeout=settings.GROQ_TIMEOUT_SECONDS,
    )


ClientIADep = Annotated[ClientIA, Depends(get_client_ia)]


def get_chatbot_service(
    client_ia: ClientIADep,
    colis_service: ColisServiceDep,
) -> ChatbotService:
    return ChatbotService(client_ia=client_ia, colis_service=colis_service)


ChatbotServiceDep = Annotated[ChatbotService, Depends(get_chatbot_service)]
