from fastapi import status


class SmartTawsilException(Exception):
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


class NotFoundException(SmartTawsilException):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message, status.HTTP_404_NOT_FOUND)


class ConflictException(SmartTawsilException):
    def __init__(self, message: str = "Resource conflict") -> None:
        super().__init__(message, status.HTTP_409_CONFLICT)


class AccessDeniedException(SmartTawsilException):
    def __init__(self, message: str = "Access denied") -> None:
        super().__init__(message, status.HTTP_403_FORBIDDEN)


class AuthenticationException(SmartTawsilException):
    def __init__(self, message: str = "Authentication failed") -> None:
        super().__init__(
            message,
            status.HTTP_401_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        )


class BusinessRuleException(SmartTawsilException):
    def __init__(self, message: str = "Business rule violation") -> None:
        super().__init__(message, status.HTTP_422_UNPROCESSABLE_CONTENT)


class ServiceUnavailableException(SmartTawsilException):
    def __init__(self, message: str = "Service temporarily unavailable") -> None:
        super().__init__(message, status.HTTP_503_SERVICE_UNAVAILABLE)
