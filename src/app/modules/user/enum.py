from enum import Enum

class UserRole(str, Enum):
    MANAGER = "MANAGER"
    DELIVERY_PERSON = "DELIVERY_PERSON"
    CLIENT = "CLIENT"
    RECIPIENT = "RECIPIENT"


class SignupType(str, Enum):
    """Public account types accepted by the signup endpoint."""

    DELIVERY = "delivery"
    CLIENT = "client"
    RECIPIENT = "recipient"
