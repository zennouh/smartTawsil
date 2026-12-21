from typing import Annotated
from fastapi import Depends

from app.core.database import DbSession
from .repository import UserRepository
from .service import UserService




def get_user_repository(
    db: DbSession
) -> UserRepository:
    return UserRepository(db)


UserRepositoryDep = Annotated[
    UserRepository,
    Depends(get_user_repository)
]


def get_user_service(
    repository: UserRepositoryDep
) -> UserService:
    return UserService(repository)


UserServiceDep = Annotated[
    UserService,
    Depends(get_user_service)
]