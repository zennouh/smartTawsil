
from typing import Generic, TypeVar
from math import ceil

from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from sqlalchemy.sql import Select

T = TypeVar('T')

class PaginationResponse(BaseModel, Generic[T]):
    data: list[T]
    total: int
    page: int
    pages: int
    has_next: bool
    has_previous: bool

def paginate(
    db: Session,
    stmt: Select,
    page: int = 1,
    page_size: int = 10
) -> PaginationResponse[T]:

    offset = (page - 1) * page_size
    # Calculate total records
    count_stmt = (
        select(func.count())
        .select_from(stmt.subquery())
    )

    total = db.scalar(count_stmt) or 0

    # Apply pagination
    paginated_stmt = (
        stmt
        .offset(offset)
        .limit(page_size)
    )

    items = list(db.scalars(paginated_stmt).all())

    pages = ceil(total /  page_size) if total else 0

    return PaginationResponse(
        data=items,
        total=total,
        page=page,
        pages=pages,
        has_next=page < pages,
        has_previous=page > 1 and pages > 0,
    )