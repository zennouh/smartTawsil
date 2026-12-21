from app.core import Base
from sqlalchemy.orm import Mapped, mapped_column, relationship 
from sqlalchemy import ForeignKey, String

import uuid

class ClientExp(Base):
    __tablename__ = "client_expediteurs"
    
    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id"), unique=True, nullable=True
    )
    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    last_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    
    email : Mapped[str] = mapped_column(
        String(200),
        unique=True,
        nullable=False
    )
    
    telephone: Mapped[str] = mapped_column(
        String(200)
    )
    
    adress: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )
    
    colis: Mapped[list["Colis"]] = relationship(
        back_populates="client_expediteur",
        cascade="all, delete"
    )
    user: Mapped["User | None"] = relationship(back_populates="client")
