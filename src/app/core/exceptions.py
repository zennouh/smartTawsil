from fastapi import status


class SDMSException(Exception):
    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.headers = headers
        super().__init__(message)


class NotFoundException(SDMSException):
    def __init__(self, message: str = "Ressource introuvable") -> None:
        super().__init__(message, status.HTTP_404_NOT_FOUND)


class ConflictException(SDMSException):
    def __init__(self, message: str = "Conflit métier") -> None:
        super().__init__(message, status.HTTP_409_CONFLICT)


class ForbiddenException(SDMSException):
    def __init__(self, message: str = "Accès interdit") -> None:
        super().__init__(message, status.HTTP_403_FORBIDDEN)


class UnauthorizedException(SDMSException):
    def __init__(self, message: str = "Authentification requise") -> None:
        super().__init__(
            message,
            status.HTTP_401_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        )


class BusinessRuleException(SDMSException):
    def __init__(self, message: str = "Règle métier non respectée") -> None:
        super().__init__(message, status.HTTP_422_UNPROCESSABLE_CONTENT)


class ServiceUnavailableException(SDMSException):
    def __init__(self, message: str = "Service temporairement indisponible") -> None:
        super().__init__(message, status.HTTP_503_SERVICE_UNAVAILABLE)
