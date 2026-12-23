from uuid import UUID

from sqlalchemy import select

from app.core.enums import RoleUtilisateur
from app.core.pagination import PaginationResponse
from app.core.repository import BaseRepository

from .models import Utilisateur


class UtilisateurRepository(BaseRepository[Utilisateur]):
    model = Utilisateur

    def add(self, utilisateur: Utilisateur) -> Utilisateur:
        self.db.add(utilisateur)
        self.db.commit()
        self.db.refresh(utilisateur)
        return utilisateur

    def get_by_id(self, utilisateur_id: UUID) -> Utilisateur | None:
        return self.db.get(Utilisateur, utilisateur_id)

    def get_by_email(self, email: str) -> Utilisateur | None:
        normalized = email.strip().lower()
        return self.db.scalar(select(Utilisateur).where(Utilisateur.email == normalized))

    def get_by_livreur_id(self, livreur_id: UUID) -> Utilisateur | None:
        return self.db.scalar(
            select(Utilisateur).where(Utilisateur.id_livreur == livreur_id)
        )

    def get_by_client_id(self, client_id: UUID) -> Utilisateur | None:
        return self.db.scalar(
            select(Utilisateur).where(Utilisateur.id_client_expediteur == client_id)
        )

    def list_utilisateurs(
        self,
        *,
        role: RoleUtilisateur | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[Utilisateur]:
        stmt = select(Utilisateur).order_by(Utilisateur.date_creation.desc())
        if role is not None:
            stmt = stmt.where(Utilisateur.role == role)
        return self.get_paginated(page, page_size, stmt)
