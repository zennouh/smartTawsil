from app.core.exceptions import ConflictException, NotFoundException


class DestinataireIntrouvableException(NotFoundException):
    def __init__(self, destinataire_id) -> None:
        super().__init__(f"Destinataire introuvable : {destinataire_id}")


class DestinataireSuppressionInterditeException(ConflictException):
    def __init__(
        self,
        message: str = "Impossible de supprimer un destinataire lié à des colis.",
    ) -> None:
        super().__init__(message)
