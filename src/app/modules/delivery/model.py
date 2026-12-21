from app.core import Base
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, ForeignKey

import uuid

class Livreur(Base):
    __tablename__ = "livreurs"
    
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
    
    telephone: Mapped[str] = mapped_column(
        String(200)
    )
    
    vehicule: Mapped[str] = mapped_column(
        String(200),
    )
    
    zone_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("zones.id"),
        nullable=False
    )

    zone: Mapped["Zone"] = relationship(
        back_populates="livreurs"
    )

    colis: Mapped[list["Colis"]] = relationship(
        back_populates="livreur"
    )
    user: Mapped["User | None"] = relationship(back_populates="delivery_person")
