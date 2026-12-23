from abc import ABC, abstractmethod
import logging

import httpx

from app.core.exceptions import ServiceUnavailableException

logger = logging.getLogger(__name__)

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"


class ClientIA(ABC):
    @abstractmethod
    def envoyer(self, messages: list[dict[str, str]]) -> str:
        """Send chat messages to an LLM provider and return the reply text."""


class GroqClientIA(ClientIA):
    def __init__(self, api_key: str, model: str, timeout: float = 15.0) -> None:
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def envoyer(self, messages: list[dict[str, str]]) -> str:
        if not self.api_key.strip():
            logger.error("Groq indisponible : cle API manquante")
            raise ServiceUnavailableException("Le service chatbot n'est pas configuré.")

        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {"model": self.model, "messages": messages}

        try:
            response = httpx.post(
                GROQ_CHAT_URL,
                headers=headers,
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()
        except httpx.TimeoutException:
            logger.error("Groq indisponible : délai dépassé (%ss)", self.timeout)
            raise ServiceUnavailableException(
                "Le service chatbot a mis trop de temps à répondre."
            )
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            if status_code == 401:
                logger.error("Groq indisponible : clé API refusée (HTTP 401)")
            elif status_code == 429:
                logger.error("Groq indisponible : quota dépassé (HTTP 429)")
            else:
                logger.error("Groq indisponible : erreur HTTP %s", status_code)
            raise ServiceUnavailableException(
                "Le service chatbot est temporairement indisponible."
            )
        except httpx.HTTPError:
            logger.error("Groq indisponible : impossible de joindre le service")
            raise ServiceUnavailableException(
                "Le service chatbot est temporairement injoignable."
            )

        return self._extraire_reponse(response)

    @staticmethod
    def _extraire_reponse(response: httpx.Response) -> str:
        try:
            body = response.json()
            content = body["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError):
            logger.error("Groq indisponible : réponse dans un format inattendu")
            raise ServiceUnavailableException(
                "Le service chatbot a renvoyé une réponse invalide."
            )

        if not isinstance(content, str) or not content.strip():
            logger.error("Groq indisponible : réponse vide")
            raise ServiceUnavailableException(
                "Le service chatbot a renvoyé une réponse vide."
            )

        return content.strip()
