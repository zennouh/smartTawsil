import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum as SQLEnum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.enums import RoleUtilisateur


class Utilisateur(Base):
    __tablename__ = "utilisateurs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[RoleUtilisateur] = mapped_column(
        SQLEnum(RoleUtilisateur, name="role_utilisateur"), nullable=False
    )
    id_livreur: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("livreurs.id"), unique=True, nullable=True
    )
    id_client_expediteur: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("client_expediteurs.id"), unique=True, nullable=True
    )
    date_creation: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    livreur: Mapped["Livreur | None"] = relationship(back_populates="compte")
    client_expediteur: Mapped["ClientExpediteur | None"] = relationship(
        back_populates="compte"
    )
    destinataire: Mapped["Destinataire | None"] = relationship(
        back_populates="utilisateur", uselist=False
    )
