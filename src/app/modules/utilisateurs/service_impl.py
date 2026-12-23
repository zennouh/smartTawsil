from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.core.enums import RoleUtilisateur
from app.core.pagination import PaginationResponse
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.clients.service import ClientService
from app.modules.destinataires.schemas import DestinataireCreate
from app.modules.destinataires.service import DestinataireService
from app.modules.livreurs.service import LivreurService

from .exceptions import (
    CompteConflitException,
    EmailDejaUtiliseException,
    IdentifiantsInvalidesException,
    UtilisateurIntrouvableException,
)
from .mapper import to_response
from .models import Utilisateur
from .repository import UtilisateurRepository
from .schemas import TokenResponse, UtilisateurCreate, UtilisateurResponse
from .service import UtilisateurService


class UtilisateurServiceImpl(UtilisateurService):
    def __init__(
        self,
        repo: UtilisateurRepository,
        livreur_service: LivreurService | None = None,
        client_service: ClientService | None = None,
        destinataire_service: DestinataireService | None = None,
    ) -> None:
        self.repo = repo
        self.livreur_service = livreur_service
        self.client_service = client_service
        self.destinataire_service = destinataire_service

    def login(self, email: str, mot_de_passe: str) -> TokenResponse:
        utilisateur = self.repo.get_by_email(email)
        if utilisateur is None or not verify_password(
            mot_de_passe, utilisateur.mot_de_passe_hash
        ):
            raise IdentifiantsInvalidesException()

        return TokenResponse(
            access_token=create_access_token(utilisateur.id, utilisateur.role)
        )

    def creer_gestionnaire(self, email: str, mot_de_passe: str) -> UtilisateurResponse:
        normalized = email.strip().lower()
        if self.repo.get_by_email(normalized) is not None:
            raise EmailDejaUtiliseException()

        utilisateur = Utilisateur(
            email=normalized,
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

        client_fiche = None
        if data.role == RoleUtilisateur.LIVREUR:
            if self.livreur_service is not None:
                self.livreur_service.obtenir(data.id_livreur)
            if self.repo.get_by_livreur_id(data.id_livreur) is not None:
                raise CompteConflitException("Ce livreur possède déjà un compte.")
        elif data.role == RoleUtilisateur.CLIENT:
            if self.client_service is not None:
                client_fiche = self.client_service.obtenir(data.id_client_expediteur)
            if self.repo.get_by_client_id(data.id_client_expediteur) is not None:
                raise CompteConflitException("Ce client possède déjà un compte.")

        utilisateur = Utilisateur(
            email=email,
            mot_de_passe_hash=hash_password(data.mot_de_passe),
            role=data.role,
            id_livreur=data.id_livreur,
            id_client_expediteur=data.id_client_expediteur,
        )
        try:
            created = self.repo.add(utilisateur)
        except IntegrityError as exc:
            self.repo.rollback()
            raise CompteConflitException("Impossible de créer ce compte (conflit).") from exc

        # Link a Destinataire profile so every CLIENT can act as sender and recipient.
        if (
            created.role == RoleUtilisateur.CLIENT
            and client_fiche is not None
            and self.destinataire_service is not None
            and self.destinataire_service.obtenir_par_utilisateur(created.id) is None
        ):
            self.destinataire_service.creer(
                DestinataireCreate(
                    nom=client_fiche.nom,
                    prenom=client_fiche.prenom,
                    email=email,
                    telephone=client_fiche.telephone,
                    adresse=client_fiche.adresse,
                ),
                id_utilisateur=created.id,
            )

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
