from math import ceil
from typing import Annotated, Generic, TypeVar

from fastapi import Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.sql import Select

T = TypeVar("T")
SchemaT = TypeVar("SchemaT", bound=BaseModel)


class PaginationParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)


def get_pagination_params(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
) -> PaginationParams:
    return PaginationParams(page=page, page_size=page_size)


PaginationParamsDep = Annotated[PaginationParams, Depends(get_pagination_params)]


class PaginationResponse(BaseModel, Generic[T]):
    data: list[T]
    total: int
    page: int
    pages: int
    has_next: bool
    has_previous: bool

    def to_schema(self, schema: type[SchemaT]) -> "PaginationResponse[SchemaT]":
        return PaginationResponse[SchemaT](
            data=[schema.model_validate(item) for item in self.data],
            total=self.total,
            page=self.page,
            pages=self.pages,
            has_next=self.has_next,
            has_previous=self.has_previous,
        )


def paginate(
    db: Session,
    stmt: Select,
    page: int = 1,
    page_size: int = 10,
) -> PaginationResponse[T]:
    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = db.scalar(count_stmt) or 0

    offset = (page - 1) * page_size
    items = list(db.scalars(stmt.offset(offset).limit(page_size)).all())
    pages = ceil(total / page_size) if total else 0

    return PaginationResponse(
        data=items,
        total=total,
        page=page,
        pages=pages,
        has_next=page < pages,
        has_previous=page > 1 and pages > 0,
    )
