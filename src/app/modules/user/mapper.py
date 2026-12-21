from .model import User
from .schemas import UserResponse


def to_response(
    user: User
) -> UserResponse:

    return UserResponse.model_validate(user)