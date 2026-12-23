from app.core.exceptions import ConflictException, NotFoundException


class ClientIntrouvableException(NotFoundException):
    def __init__(self, client_id) -> None:
        super().__init__(f"Client expéditeur introuvable : {client_id}")


class ClientConflitException(ConflictException):
    def __init__(self, message: str = "Email déjà utilisé.") -> None:
        super().__init__(message)
