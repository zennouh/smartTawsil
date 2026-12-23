from app.core.exceptions import (
    BusinessRuleException,
    ConflictException,
    ForbiddenException,
    NotFoundException,
)


class ColisIntrouvableException(NotFoundException):
    def __init__(self, identifiant) -> None:
        super().__init__(f"Colis introuvable : {identifiant}")


class ColisConflitException(ConflictException):
    def __init__(self, message: str) -> None:
        super().__init__(message)


class ColisNonAssigneException(ForbiddenException):
    def __init__(self, message: str = "Vous n'êtes pas le livreur assigné à ce colis.") -> None:
        super().__init__(message)


class ColisRegleMetierException(BusinessRuleException):
    def __init__(self, message: str) -> None:
        super().__init__(message)
