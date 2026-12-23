from fastapi import APIRouter

from .dependencies import ChatbotServiceDep
from .schemas import QuestionChatbot, ReponseChatbot

chatbot_router = APIRouter(prefix="/chatbot", tags=["chatbot"])


@chatbot_router.post("/messages", response_model=ReponseChatbot)
def envoyer_message(data: QuestionChatbot, service: ChatbotServiceDep):
    return service.repondre(data)
