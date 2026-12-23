import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Livreur(Base):
    __tablename__ = "livreurs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    nom: Mapped[str] = mapped_column(String(200), nullable=False)
    prenom: Mapped[str] = mapped_column(String(200), nullable=False)
    telephone: Mapped[str] = mapped_column(String(50), nullable=False)
    vehicule: Mapped[str] = mapped_column(String(100), nullable=False)
    id_zone: Mapped[uuid.UUID] = mapped_column(ForeignKey("zones.id"), nullable=False)

    zone: Mapped["Zone"] = relationship(back_populates="livreurs")
    colis: Mapped[list["Colis"]] = relationship(back_populates="livreur")
    compte: Mapped["Utilisateur | None"] = relationship(
        back_populates="livreur", uselist=False
    )
