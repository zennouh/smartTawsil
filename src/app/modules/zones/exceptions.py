from app.core.exceptions import ConflictException, NotFoundException


class ZoneIntrouvableException(NotFoundException):
    def __init__(self, zone_id) -> None:
        super().__init__(f"Zone introuvable : {zone_id}")


class ZoneConflitException(ConflictException):
    def __init__(self, message: str = "Nom ou code postal déjà utilisé.") -> None:
        super().__init__(message)
