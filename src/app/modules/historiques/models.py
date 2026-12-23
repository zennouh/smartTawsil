import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class HistoriqueLivraison(Base):
    __tablename__ = "historiques_livraisons"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    id_colis: Mapped[uuid.UUID] = mapped_column(ForeignKey("colis.id"), nullable=False)
    statut: Mapped[str] = mapped_column(String(50), nullable=False)
    date_changement: Mapped[datetime] = mapped_column(
        DateTime, default=_utc_now_naive, nullable=False
    )
    commentaire: Mapped[str | None] = mapped_column(Text, nullable=True)

    colis: Mapped["Colis"] = relationship(back_populates="historiques")
