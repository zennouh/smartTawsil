"""FastAPI dependencies for JWT authentication and role/ownership authorization."""

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from .enum import UserRole
from .exceptions import AccessDeniedException, AuthenticationException
from .security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    """Identity extracted from a verified bearer JWT."""

    id: UUID
    role: UserRole


def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)],
) -> CurrentUser:
    if not token:
        raise AuthenticationException("Missing bearer token")

    payload = decode_access_token(token)
    if payload is None:
        raise AuthenticationException("Invalid or expired token")

    try:
        return CurrentUser(
            id=UUID(str(payload["sub"])),
            role=UserRole(payload["role"]),
        )
    except (KeyError, TypeError, ValueError):
        raise AuthenticationException("Invalid authentication token")


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]


def require_roles(*allowed_roles: UserRole):
    allowed = frozenset(allowed_roles)

    def dependency(current_user: CurrentUserDep) -> CurrentUser:
        if current_user.role not in allowed:
            raise AccessDeniedException("You do not have permission for this action")
        return current_user

    return dependency


ManagerUserDep = Annotated[CurrentUser, Depends(require_roles(UserRole.MANAGER))]


def require_manager_or_owner(
    current_user: CurrentUser,
    owner_user_id: UUID | None,
    owner_role: UserRole,
) -> None:
    if current_user.role == UserRole.MANAGER:
        return

    if current_user.role == owner_role and current_user.id == owner_user_id:
        return

    raise AccessDeniedException("You do not have permission to access this resource")
