from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.repository import BaseRepository
from app.modules.zone.model import Zone

from .model import User


class UserRepository(BaseRepository[User]):
    model = User

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def get_by_email(self, email: str) -> User | None:
        normalized = email.strip().lower()
        return self.db.scalar(select(User).where(User.email == normalized))

    def zone_exists(self, zone_id: UUID) -> bool:
        return self.db.get(Zone, zone_id) is not None

    def add(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def add_with_profile(self, user: User, profile: object) -> User:
        self.db.add_all([user, profile])
        self.db.commit()
        self.db.refresh(user)
        return user

    def rollback(self) -> None:
        self.db.rollback()
