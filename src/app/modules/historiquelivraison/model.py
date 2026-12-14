import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core import Base


class HistoriqueLivraison(Base):
    __tablename__ = "historiques_livraisons"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )


    statut: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    date_changement: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    commentaire: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )
    
    id_colis: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("colis.id"),
        nullable=False
    )
    
    colis: Mapped["Colis"] = relationship(
        back_populates="historiques"
    )