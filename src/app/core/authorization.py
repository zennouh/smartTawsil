"""FastAPI dependencies for role- and resource-based authorization."""

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request

from .exceptions import AccessDeniedException, AuthenticationException


MANAGER_ROLE = "MANAGER"
CLIENT_ROLE = "CLIENT"
RECIPIENT_ROLE = "RECIPIENT"
DELIVERY_PERSON_ROLE = "DELIVERY_PERSON"
VALID_ROLES = frozenset({
    MANAGER_ROLE,
    CLIENT_ROLE,
    RECIPIENT_ROLE,
    DELIVERY_PERSON_ROLE,
})


@dataclass(frozen=True)
class CurrentUser:
    """The identity represented by an already verified JWT."""

    id: UUID
    role: str


def get_current_user(request: Request) -> CurrentUser:
    payload = getattr(request.state, "jwt_payload", None)
    if not isinstance(payload, dict):
        raise AuthenticationException("Authentication credentials are missing")

    try:
        current_user = CurrentUser(
            id=UUID(str(payload["sub"])),
            role=str(payload["role"]),
        )
    except (KeyError, TypeError, ValueError):
        raise AuthenticationException("Invalid authentication token")

    if current_user.role not in VALID_ROLES:
        raise AuthenticationException("Invalid authentication token")

    return current_user


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]


def require_roles(*allowed_roles: str):
    def dependency(current_user: CurrentUserDep) -> CurrentUser:
        if current_user.role not in allowed_roles:
            raise AccessDeniedException("You do not have permission for this action")
        return current_user

    return dependency


ManagerUserDep = Annotated[
    CurrentUser,
    Depends(require_roles(MANAGER_ROLE)),
]


def require_manager_or_owner(
    current_user: CurrentUser,
    owner_user_id: UUID | None,
    owner_role: str,
) -> None:
    if current_user.role == MANAGER_ROLE:
        return

    if current_user.role == owner_role and current_user.id == owner_user_id:
        return

    raise AccessDeniedException("You do not have permission to access this resource")
