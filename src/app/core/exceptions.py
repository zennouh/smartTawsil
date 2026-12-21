from fastapi import status
class SmartTawsilException(Exception):

    def __init__(
        self,
        message: str,
        status_code: int = 400
    ):
        self.message = message
        self.status_code = status_code

        super().__init__(message)



class NotFoundException(SmartTawsilException):

    def __init__(self, message="Resource not found"):
        super().__init__(message, status.HTTP_404_NOT_FOUND)


class ConflictException(SmartTawsilException):

    def __init__(self, message="Resource conflict"):
        super().__init__(message, 409)


class AccessDeniedException(SmartTawsilException):

    def __init__(self, message="Access denied"):
        super().__init__(message, 403)


class AuthenticationException(SmartTawsilException):

    def __init__(self, message="Authentication failed"):
        super().__init__(message, status.HTTP_401_UNAUTHORIZED)


class BusinessRuleException(SmartTawsilException):

    def __init__(self, message="Business rule violation"):
        super().__init__(message, 422)
