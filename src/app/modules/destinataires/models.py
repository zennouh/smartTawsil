import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Destinataire(Base):
    __tablename__ = "destinataires"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    id_utilisateur: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("utilisateurs.id", ondelete="SET NULL"),
        unique=True,
        nullable=True,
    )
    nom: Mapped[str] = mapped_column(String(200), nullable=False)
    prenom: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    telephone: Mapped[str] = mapped_column(String(50), nullable=False)
    adresse: Mapped[str] = mapped_column(String(255), nullable=False)

    colis: Mapped[list["Colis"]] = relationship(back_populates="destinataire")
    utilisateur: Mapped["Utilisateur | None"] = relationship(back_populates="destinataire")
