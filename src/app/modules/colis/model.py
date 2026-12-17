import uuid
from datetime import datetime

from sqlalchemy import String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core import Base


class Colis(Base):
    __tablename__ = "colis"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    numero_suivi: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    poids: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    statut: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    priorite: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    ville_destination: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    date_creation: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    chemin_preuve_livraison: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    id_client_expediteur: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("client_expediteurs.id"),
        nullable=False
    )

    id_destinataire: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("destinataires.id"),
        nullable=False
    )

    id_zone: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("zones.id"),
        nullable=False
    )
    
    zone: Mapped["Zone"] = relationship(
        back_populates="colis"
    )

    id_livreur: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("livreurs.id"),
        nullable=True
    )
    
    livreur: Mapped["Livreur | None"] = relationship(
        back_populates="colis"
    )
    
    client_expediteur: Mapped["ClientExp"] = relationship(
        back_populates="colis"
    )
    
    destinataire: Mapped["Destinataire"] = relationship(
        back_populates="colis"
    )
    
    
    historiques: Mapped[list["HistoriqueLivraison"]] = relationship(
        back_populates="colis",
        cascade="all, delete-orphan"
    )