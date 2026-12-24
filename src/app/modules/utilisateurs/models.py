import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum as SQLEnum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.enums import RoleUtilisateur


class Utilisateur(Base):
    __tablename__ = "utilisateurs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    nom: Mapped[str | None] = mapped_column(String(200), nullable=True)
    prenom: Mapped[str | None] = mapped_column(String(200), nullable=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    telephone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    adresse: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[RoleUtilisateur] = mapped_column(
        SQLEnum(RoleUtilisateur, name="role_utilisateur"), nullable=False
    )
    id_livreur: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("livreurs.id"), unique=True, nullable=True
    )
    date_creation: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    livreur: Mapped["Livreur | None"] = relationship(back_populates="compte")
    clients_expediteurs: Mapped[list["ClientExpediteur"]] = relationship(
        back_populates="utilisateur"
    )
    destinataires: Mapped[list["Destinataire"]] = relationship(
        back_populates="utilisateur"
    )
