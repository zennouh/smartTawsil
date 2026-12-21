from app.core import AuthenticationException, ConflictException


class EmailAlreadyExistsException(ConflictException):

    def __init__(self):
        super().__init__(
            "A user with this email already exists."
        )


class InvalidCredentialsException(AuthenticationException):

    def __init__(self):
        super().__init__("Invalid email or password")
