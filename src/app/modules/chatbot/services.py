from pathlib import Path

from app.modules.colis.schemas import SuiviColisResponse
from app.modules.colis.services import ColisService

from .client_ia import ClientIA
from .schemas import QuestionChatbot, ReponseChatbot

_PROMPT_PATH = Path(__file__).parent / "prompt_systeme.txt"


def lire_prompt_systeme() -> str:
    return _PROMPT_PATH.read_text(encoding="utf-8").strip()


def construire_contexte(suivi: SuiviColisResponse) -> str:
    lignes = [
        "Contexte du colis (donnees publiques uniquement) :",
        f"- Numero de suivi : {suivi.numero_suivi}",
        f"- Statut actuel : {suivi.statut.value}",
        f"- Priorite : {suivi.priorite.value}",
        f"- Ville de destination : {suivi.ville_destination}",
        f"- Date de creation : {suivi.date_creation.isoformat()}",
    ]

    if suivi.historique:
        lignes.append("- Historique :")
        for etape in suivi.historique:
            lignes.append(f"  - {etape.statut} ({etape.date_changement.isoformat()})")
    else:
        lignes.append("- Historique : aucune etape enregistree")

    return "\n".join(lignes)


class ChatbotService:
    def __init__(self, client_ia: ClientIA, colis_service: ColisService) -> None:
        self.client_ia = client_ia
        self.colis_service = colis_service

    def repondre(self, data: QuestionChatbot) -> ReponseChatbot:
        messages = [{"role": "system", "content": lire_prompt_systeme()}]

        if data.numero_suivi is not None:
            suivi = self.colis_service.suivre(data.numero_suivi)
            messages.append({"role": "system", "content": construire_contexte(suivi)})

        messages.append({"role": "user", "content": data.question})
        reponse = self.client_ia.envoyer(messages)
        return ReponseChatbot(reponse=reponse)
