from app.core.exceptions import NotFoundException


class HistoriqueIntrouvableException(NotFoundException):
    def __init__(self, historique_id) -> None:
        super().__init__(f"Historique introuvable : {historique_id}")
