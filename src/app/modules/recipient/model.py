import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core import Base


class Destinataire(Base):
    __tablename__ = "destinataires"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    last_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    telephone: Mapped[str] = mapped_column(String(200), nullable=False)
    adress: Mapped[str] = mapped_column(String(200), nullable=False)

    colis: Mapped[list["Colis"]] = relationship(back_populates="destinataire")
    user: Mapped["User | None"] = relationship(back_populates="recipient")
