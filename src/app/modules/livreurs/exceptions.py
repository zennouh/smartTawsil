from app.core.exceptions import ConflictException, NotFoundException


class LivreurIntrouvableException(NotFoundException):
    def __init__(self, livreur_id) -> None:
        super().__init__(f"Livreur introuvable : {livreur_id}")


class LivreurConflitException(ConflictException):
    def __init__(self, message: str = "Opération impossible pour ce livreur.") -> None:
        super().__init__(message)
