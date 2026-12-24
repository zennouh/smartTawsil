from app.core.exceptions import (
    BusinessRuleException,
    ConflictException,
    NotFoundException,
    UnauthorizedException,
)


class IdentifiantsInvalidesException(UnauthorizedException):
    def __init__(self) -> None:
        super().__init__("Email ou mot de passe incorrect")


class EmailDejaUtiliseException(ConflictException):
    def __init__(self) -> None:
        super().__init__("Un compte avec cet email existe déjà.")


class UtilisateurIntrouvableException(NotFoundException):
    def __init__(self, utilisateur_id) -> None:
        super().__init__(f"Utilisateur introuvable : {utilisateur_id}")


class CompteConflitException(ConflictException):
    def __init__(self, message: str) -> None:
        super().__init__(message)


class RoleInvalideException(BusinessRuleException):
    def __init__(self, message: str) -> None:
        super().__init__(message)
