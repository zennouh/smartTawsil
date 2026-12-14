from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from .config import settings

def get_engine(url:str):
    return create_engine(url, echo=True, pool_pre_ping=True)

SessionLocal = sessionmaker(
    bind=get_engine(settings.DATABASE_URL)
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    
    finally:
        db.close()    