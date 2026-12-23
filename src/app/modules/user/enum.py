from enum import Enum

from app.core.enum import UserRole


class SignupType(str, Enum):
    DELIVERY = "delivery"
    CLIENT = "client"
    RECIPIENT = "recipient"


__all__ = ["SignupType", "UserRole"]
