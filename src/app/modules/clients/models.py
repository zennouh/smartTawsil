import uuid

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ClientExpediteur(Base):
    __tablename__ = "client_expediteurs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    nom: Mapped[str] = mapped_column(String(200), nullable=False)
    prenom: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    telephone: Mapped[str] = mapped_column(String(50), nullable=False)
    adresse: Mapped[str] = mapped_column(String(255), nullable=False)

    colis: Mapped[list["Colis"]] = relationship(back_populates="client_expediteur")
    compte: Mapped["Utilisateur | None"] = relationship(
        back_populates="client_expediteur", uselist=False
    )
