from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.core.enums import RoleUtilisateur
from app.core.pagination import PaginationResponse
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.livreurs.service import LivreurService

from .exceptions import (
    CompteConflitException,
    EmailDejaUtiliseException,
    IdentifiantsInvalidesException,
    RoleInvalideException,
    UtilisateurIntrouvableException,
)
from .mapper import to_response
from .models import Utilisateur
from .repository import UtilisateurRepository
from .schemas import (
    ChangerRoleRequest,
    TokenResponse,
    UtilisateurCreate,
    UtilisateurResponse,
)
from .service import UtilisateurService


class UtilisateurServiceImpl(UtilisateurService):
    def __init__(
        self,
        repo: UtilisateurRepository,
        livreur_service: LivreurService | None = None,
    ) -> None:
        self.repo = repo
        self.livreur_service = livreur_service

    def login(self, email: str, mot_de_passe: str) -> TokenResponse:
        utilisateur = self.repo.get_by_email(email)
        if utilisateur is None or not verify_password(
            mot_de_passe, utilisateur.mot_de_passe_hash
        ):
            raise IdentifiantsInvalidesException()

        return TokenResponse(
            access_token=create_access_token(utilisateur.id, utilisateur.role)
        )

    def creer_gestionnaire(
        self,
        email: str,
        mot_de_passe: str,
        *,
        nom: str | None = None,
        prenom: str | None = None,
        telephone: str | None = None,
        adresse: str | None = None,
    ) -> UtilisateurResponse:
        normalized = email.strip().lower()
        if self.repo.get_by_email(normalized) is not None:
            raise EmailDejaUtiliseException()

        utilisateur = Utilisateur(
            nom=nom,
            prenom=prenom,
            email=normalized,
            telephone=telephone,
            adresse=adresse,
            mot_de_passe_hash=hash_password(mot_de_passe),
            role=RoleUtilisateur.GESTIONNAIRE,
        )
        try:
            return to_response(self.repo.add(utilisateur))
        except IntegrityError as exc:
            self.repo.rollback()
            raise EmailDejaUtiliseException() from exc

    def creer(self, data: UtilisateurCreate) -> UtilisateurResponse:
        email = str(data.email).strip().lower()
        if self.repo.get_by_email(email) is not None:
            raise EmailDejaUtiliseException()

        utilisateur = Utilisateur(
            nom=data.nom,
            prenom=data.prenom,
            email=email,
            telephone=data.telephone,
            adresse=data.adresse,
            mot_de_passe_hash=hash_password(data.mot_de_passe),
            role=RoleUtilisateur.CLIENT,
        )
        try:
            created = self.repo.add(utilisateur)
        except IntegrityError as exc:
            self.repo.rollback()
            raise EmailDejaUtiliseException() from exc

        return to_response(created)

    def lister(
        self,
        *,
        role: RoleUtilisateur | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[UtilisateurResponse]:
        return self.repo.list_utilisateurs(
            role=role,
            page=page,
            page_size=page_size,
        ).to_schema(UtilisateurResponse)

    def obtenir(self, utilisateur_id: UUID) -> UtilisateurResponse:
        utilisateur = self.repo.get_by_id(utilisateur_id)
        if utilisateur is None:
            raise UtilisateurIntrouvableException(utilisateur_id)
        return to_response(utilisateur)

    def obtenir_ou_none(self, utilisateur_id: UUID) -> UtilisateurResponse | None:
        utilisateur = self.repo.get_by_id(utilisateur_id)
        return to_response(utilisateur) if utilisateur is not None else None

    def _validate_livreur_assignment(
        self, utilisateur: Utilisateur, livreur_id: UUID
    ) -> None:
        if self.livreur_service is not None:
            self.livreur_service.obtenir(livreur_id)
        existing = self.repo.get_by_livreur_id(livreur_id)
        if existing is not None and existing.id != utilisateur.id:
            raise CompteConflitException("Ce livreur possède déjà un compte.")
        if (
            utilisateur.id_livreur is not None
            and utilisateur.id_livreur != livreur_id
            and self.livreur_service is not None
            and self.livreur_service.compter_colis_non_livres(utilisateur.id_livreur) > 0
        ):
            raise CompteConflitException(
                "Impossible de changer le livreur tant que l'ancien livreur a des colis non livrés."
            )

    def promouvoir_livreur(
        self, utilisateur_id: UUID, livreur_id: UUID
    ) -> UtilisateurResponse:
        utilisateur = self.repo.get_by_id(utilisateur_id)
        if utilisateur is None:
            raise UtilisateurIntrouvableException(utilisateur_id)
        if utilisateur.role != RoleUtilisateur.CLIENT:
            raise CompteConflitException(
                "Seul un compte CLIENT peut être promu en LIVREUR."
            )
        self._validate_livreur_assignment(utilisateur, livreur_id)

        try:
            return to_response(
                self.repo.update(
                    utilisateur,
                    {"role": RoleUtilisateur.LIVREUR, "id_livreur": livreur_id},
                )
            )
        except IntegrityError as exc:
            self.repo.rollback()
            raise CompteConflitException(
                "Impossible de promouvoir ce compte (conflit)."
            ) from exc

    def changer_role(
        self, 
        utilisateur_id: UUID,
        data: ChangerRoleRequest,
        acteur_id: UUID
    ) -> UtilisateurResponse:
        if utilisateur_id == acteur_id and data.role != RoleUtilisateur.GESTIONNAIRE:
            raise CompteConflitException(
                "Impossible de rétrograder votre propre compte gestionnaire."
            )

        utilisateur = self.repo.get_by_id(data.id)
        if utilisateur is None:
            raise UtilisateurIntrouvableException(utilisateur_id)

        if data.role == RoleUtilisateur.CLIENT:
            if data.id is not None:
                raise RoleInvalideException(
                    "Un compte CLIENT ne peut pas être lié à un id_livreur."
                )
            if (
                utilisateur.id_livreur is not None
                and self.livreur_service is not None
                and self.livreur_service.compter_colis_non_livres(
                    utilisateur.id_livreur
                )
                > 0
            ):
                raise CompteConflitException(
                    "Impossible de passer en CLIENT tant que le livreur a des colis non livrés."
                )
            next_livreur_id = None
        elif data.role == RoleUtilisateur.LIVREUR:
            target_livreur_id = (
                data.id_livreur
                if data.id_livreur is not None
                else utilisateur.id_livreur
            )
            if target_livreur_id is None:
                raise RoleInvalideException(
                    "Un compte LIVREUR doit être associé à un id_livreur."
                )
            self._validate_livreur_assignment(utilisateur, target_livreur_id)
            next_livreur_id = target_livreur_id
        else:
            if data.id_livreur is not None:
                self._validate_livreur_assignment(utilisateur, data.id_livreur)
                next_livreur_id = data.id_livreur
            else:
                next_livreur_id = utilisateur.id_livreur

        try:
            return to_response(
                self.repo.update(
                    utilisateur,
                    {"role": data.role, "id_livreur": next_livreur_id},
                )
            )
        except IntegrityError as exc:
            self.repo.rollback()
            raise CompteConflitException(
                "Impossible de modifier le rôle de ce compte (conflit)."
            ) from exc

    def supprimer(self, utilisateur_id: UUID, acteur_id: UUID) -> None:
        if utilisateur_id == acteur_id:
            raise CompteConflitException(
                "Impossible de supprimer votre propre compte."
            )

        utilisateur = self.repo.get_by_id(utilisateur_id)
        if utilisateur is None:
            raise UtilisateurIntrouvableException(utilisateur_id)

        if (
            utilisateur.role == RoleUtilisateur.LIVREUR
            and utilisateur.id_livreur is not None
            and self.livreur_service is not None
            and self.livreur_service.compter_colis_non_livres(utilisateur.id_livreur) > 0
        ):
            raise CompteConflitException(
                "Impossible de supprimer le compte d'un livreur ayant des colis non livrés."
            )

        # Deleting the account never deletes the linked client/livreur/destinataire profile.
        self.repo.delete(utilisateur)
