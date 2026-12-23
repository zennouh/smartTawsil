from fastapi import APIRouter

from .dependencies import ChatbotServiceDep
from .schemas import QuestionChatbot, ReponseChatbot

router = APIRouter(prefix="/chatbot", tags=["chatbot"])


@router.post("/messages", response_model=ReponseChatbot)
def envoyer_message(data: QuestionChatbot, service: ChatbotServiceDep):
    return service.repondre(data)
