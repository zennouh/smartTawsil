from app.core import Base
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, ForeignKey

import uuid

class Zone(Base):
    __tablename__ = "zones"
    
    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=False,
        unique=True,
    )
    
    code_postal: Mapped[int] = mapped_column(
        nullable=False,
    )
    
    livreurs: Mapped[list["Livreur"]] = relationship(
        back_populates="zone"
    )
    
    colis: Mapped[list["Colis"]] = relationship(
        back_populates="zone"
    )
    
    