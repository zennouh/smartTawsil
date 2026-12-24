from typing import Any, Generic, TypeVar
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.sql import Select

from .pagination import PaginationResponse, paginate

ModelT = TypeVar("ModelT")


class BaseRepository(Generic[ModelT]):
    """Reusable CRUD helpers for SQLAlchemy ORM repositories."""

    model: type[ModelT]

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, entity_id: UUID) -> ModelT | None:
        return self.db.get(self.model, entity_id)

    def get_all(self, stmt: Select | None = None) -> list[ModelT]:
        query = stmt if stmt is not None else select(self.model)
        return list(self.db.scalars(query).all())

    def get_paginated(
        self,
        page: int = 1,
        page_size: int = 10,
        stmt: Select | None = None,
    ) -> PaginationResponse[ModelT]:
        query = stmt if stmt is not None else select(self.model)
        return paginate(self.db, query, page, page_size)

    def create(self, data: dict[str, Any], *, commit: bool = True) -> ModelT:
        instance = self.model(**data)
        self.db.add(instance)
        if commit:
            self.db.commit()
            self.db.refresh(instance)
        else:
            self.db.flush()
        return instance

    def update(
        self,
        instance: ModelT,
        data: dict[str, Any],
        *,
        commit: bool = True,
    ) -> ModelT:
        for key, value in data.items():
            setattr(instance, key, value)
        if commit:
            self.db.commit()
            self.db.refresh(instance)
        else:
            self.db.flush()
        return instance

    def delete(self, instance: ModelT) -> None:
        self.db.delete(instance)
        self.db.commit()

    def rollback(self) -> None:
        self.db.rollback()
