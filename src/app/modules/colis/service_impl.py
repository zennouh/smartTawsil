from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import UploadFile
from sqlalchemy.exc import IntegrityError

from app.core.enums import PrioriteColis, StatutColis
from app.core.pagination import PaginationResponse
from app.modules.clients.service import ClientService
from app.modules.destinataires.service import DestinataireService
from app.modules.historiques.schemas import HistoriqueResponse
from app.modules.historiques.service import HistoriqueService
from app.modules.livreurs.service import LivreurService
from app.modules.zones.service import ZoneService

from .exceptions import (
    ColisConflitException,
    ColisIntrouvableException,
    ColisNonAssigneException,
    ColisRegleMetierException,
)
from .mapper import to_response, to_suivi_response
from .models import Colis
from .repository import ColisRepository
from .schemas import (
    ChangementStatutRequest,
    ColisCreate,
    ColisResponse,
    ColisUpdate,
    SuiviColisResponse,
)
from .service import ColisService

_LIFECYCLE_ORDER: tuple[StatutColis, ...] = (
    StatutColis.CREE,
    StatutColis.COLLECTE,
    StatutColis.EN_STOCK,
    StatutColis.EN_TRANSIT,
    StatutColis.LIVRE,
)
_NEXT_STATUS: dict[StatutColis, StatutColis] = dict(
    zip(_LIFECYCLE_ORDER, _LIFECYCLE_ORDER[1:])
)
_ASSIGNABLE_STATUSES = frozenset({
    StatutColis.CREE,
    StatutColis.COLLECTE,
    StatutColis.EN_STOCK,
})
_CREE_ONLY_FIELDS = frozenset({
    "description",
    "poids",
    "ville_destination",
    "id_destinataire",
    "id_zone",
})

MAX_PROOF_SIZE_BYTES = 5 * 1024 * 1024
UPLOAD_DIR = Path("uploads/preuves")
_ALLOWED_PROOF_SIGNATURES: dict[str, tuple[tuple[bytes, ...], str]] = {
    "image/jpeg": ((b"\xff\xd8\xff",), ".jpg"),
    "image/png": ((b"\x89PNG\r\n\x1a\n",), ".png"),
    "application/pdf": ((b"%PDF-",), ".pdf"),
}


def _detect_proof_extension(content_type: str | None, content: bytes) -> str:
    if content_type in _ALLOWED_PROOF_SIGNATURES:
        signatures, ext = _ALLOWED_PROOF_SIGNATURES[content_type]
        if any(content.startswith(sig) for sig in signatures):
            return ext
    raise ColisRegleMetierException(
        "Fichier invalide : seuls les fichiers JPEG, PNG ou PDF jusqu'à 5 Mo sont autorisés."
    )


class ColisServiceImpl(ColisService):
    def __init__(
        self,
        repo: ColisRepository,
        client_service: ClientService,
        destinataire_service: DestinataireService,
        zone_service: ZoneService,
        livreur_service: LivreurService,
        historique_service: HistoriqueService,
    ) -> None:
        self.repo = repo
        self.client_service = client_service
        self.destinataire_service = destinataire_service
        self.zone_service = zone_service
        self.livreur_service = livreur_service
        self.historique_service = historique_service

    def _get_or_404(self, colis_id: UUID) -> Colis:
        colis = self.repo.get_by_id(colis_id)
        if colis is None:
            raise ColisIntrouvableException(colis_id)
        return colis

    def _generate_numero_suivi(self) -> str:
        year = datetime.now(timezone.utc).year
        prefix = f"SL-{year}-"
        latest = self.repo.get_latest_numero_suivi(prefix)
        next_seq = 1
        if latest is not None:
            suffix = latest.removeprefix(prefix)
            if suffix.isdigit():
                next_seq = int(suffix) + 1
        return f"{prefix}{next_seq:06d}"

    @staticmethod
    def _require_assigned_livreur(colis: Colis, livreur_id: UUID) -> None:
        if colis.id_livreur is None:
            raise ColisConflitException(
                "Aucun livreur n'est encore assigné à ce colis."
            )
        if colis.id_livreur != livreur_id:
            raise ColisNonAssigneException()

    def creer_pour_client(self, client_id: UUID, data: ColisCreate) -> ColisResponse:
        self.client_service.obtenir(client_id)
        self.destinataire_service.obtenir(data.id_destinataire)
        self.zone_service.obtenir(data.id_zone)

        for _ in range(3):
            colis = Colis(
                numero_suivi=self._generate_numero_suivi(),
                description=data.description,
                poids=data.poids,
                statut=StatutColis.CREE.value,
                priorite=data.priorite.value,
                ville_destination=data.ville_destination,
                id_client_expediteur=client_id,
                id_destinataire=data.id_destinataire,
                id_zone=data.id_zone,
                id_livreur=None,
            )
            try:
                saved = self.repo.save_with_historique(
                    colis,
                    statut=StatutColis.CREE.value,
                    commentaire="Création du colis",
                )
                return to_response(saved)
            except IntegrityError:
                continue

        raise ColisConflitException("Impossible de générer un numéro de suivi unique.")

    def lister_pour_client(
        self,
        client_id: UUID,
        *,
        destinataire_id: UUID | None = None,
        role: str = "all",
        statut: StatutColis | None = None,
        priorite: PrioriteColis | None = None,
        zone_id: UUID | None = None,
        ville: str | None = None,
        sort_by: str = "date_creation",
        order: str = "desc",
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[ColisResponse]:
        self.client_service.obtenir(client_id)
        return self.repo.list_colis(
            client_id=client_id,
            destinataire_id=destinataire_id,
            participant_role=role,
            statut=statut,
            priorite=priorite,
            zone_id=zone_id,
            ville=ville,
            sort_by=sort_by,
            order=order,
            page=page,
            page_size=page_size,
        ).to_schema(ColisResponse)

    def lister_pour_livreur(
        self,
        livreur_id: UUID,
        *,
        statut: StatutColis | None = None,
        priorite: PrioriteColis | None = None,
        zone_id: UUID | None = None,
        ville: str | None = None,
        sort_by: str = "date_creation",
        order: str = "desc",
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[ColisResponse]:
        self.livreur_service.obtenir(livreur_id)
        return self.repo.list_colis(
            livreur_id=livreur_id,
            statut=statut,
            priorite=priorite,
            zone_id=zone_id,
            ville=ville,
            sort_by=sort_by,
            order=order,
            page=page,
            page_size=page_size,
        ).to_schema(ColisResponse)

    def lister(
        self,
        *,
        query: str | None = None,
        statut: StatutColis | None = None,
        priorite: PrioriteColis | None = None,
        zone_id: UUID | None = None,
        ville: str | None = None,
        livreur_id: UUID | None = None,
        sort_by: str = "date_creation",
        order: str = "asc",
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[ColisResponse]:
        return self.repo.list_colis(
            query=query,
            statut=statut,
            priorite=priorite,
            zone_id=zone_id,
            ville=ville,
            livreur_id=livreur_id,
            sort_by=sort_by,
            order=order,
            page=page,
            page_size=page_size,
        ).to_schema(ColisResponse)

    def obtenir(self, colis_id: UUID) -> ColisResponse:
        return to_response(self._get_or_404(colis_id))

    def modifier(self, colis_id: UUID, data: ColisUpdate) -> ColisResponse:
        colis = self._get_or_404(colis_id)
        if colis.statut == StatutColis.LIVRE.value:
            raise ColisConflitException("Un colis livré n'est plus modifiable.")

        payload = data.model_dump(exclude_unset=True)
        if not payload:
            return to_response(colis)

        restricted = _CREE_ONLY_FIELDS.intersection(payload.keys())
        if restricted and colis.statut != StatutColis.CREE.value:
            raise ColisConflitException(
                "Seule la priorité est modifiable après le statut CREE."
            )

        if "id_destinataire" in payload and payload["id_destinataire"] is not None:
            self.destinataire_service.obtenir(payload["id_destinataire"])

        cancelled_comment: str | None = None
        if "id_zone" in payload and payload["id_zone"] is not None:
            new_zone_id = payload["id_zone"]
            self.zone_service.obtenir(new_zone_id)
            if new_zone_id != colis.id_zone and colis.id_livreur is not None:
                prev_livreur = self.livreur_service.obtenir(colis.id_livreur)
                cancelled_comment = (
                    f"Annulation de l'affectation du livreur {prev_livreur.nom} "
                    f"{prev_livreur.prenom} (statut : {colis.statut}) suite au changement de zone."
                )
                colis.id_livreur = None

        if "priorite" in payload and payload["priorite"] is not None:
            payload["priorite"] = payload["priorite"].value

        for key, value in payload.items():
            setattr(colis, key, value)

        if cancelled_comment is not None:
            saved = self.repo.save_with_historique(
                colis,
                statut=colis.statut,
                commentaire=cancelled_comment,
            )
            return to_response(saved)

        return to_response(self.repo.update(colis, {}))

    def supprimer(self, colis_id: UUID) -> None:
        colis = self._get_or_404(colis_id)
        if colis.statut != StatutColis.CREE.value:
            raise ColisConflitException("Seul un colis au statut CREE peut être supprimé.")
        self.repo.delete(colis)

    def affecter_livreur(self, colis_id: UUID, livreur_id: UUID) -> ColisResponse:
        colis = self._get_or_404(colis_id)
        if StatutColis(colis.statut) not in _ASSIGNABLE_STATUSES:
            raise ColisConflitException(
                "L'affectation est autorisée uniquement aux statuts CREE, COLLECTE et EN_STOCK."
            )

        livreur = self.livreur_service.obtenir(livreur_id)
        if livreur.id_zone != colis.id_zone:
            raise ColisRegleMetierException(
                "Le livreur n'appartient pas à la zone du colis."
            )

        colis.id_livreur = livreur.id
        commentaire = (
            f"Affectation au livreur {livreur.nom} {livreur.prenom} "
            f"(statut : {colis.statut})."
        )
        saved = self.repo.save_with_historique(
            colis,
            statut=colis.statut,
            commentaire=commentaire,
        )
        return to_response(saved)

    def changer_statut(
        self,
        livreur_id: UUID,
        colis_id: UUID,
        data: ChangementStatutRequest,
    ) -> ColisResponse:
        colis = self._get_or_404(colis_id)
        self._require_assigned_livreur(colis, livreur_id)

        current_statut = StatutColis(colis.statut)
        expected_next = _NEXT_STATUS.get(current_statut)
        if expected_next is None or data.statut != expected_next:
            raise ColisConflitException(
                f"Transition invalide de {current_statut.value} vers {data.statut.value}."
            )

        if data.statut == StatutColis.LIVRE and not colis.chemin_preuve_livraison:
            raise ColisRegleMetierException(
                "Une preuve de livraison est obligatoire pour passer au statut LIVRE."
            )

        colis.statut = data.statut.value
        saved = self.repo.save_with_historique(
            colis,
            statut=colis.statut,
            commentaire=data.commentaire,
        )
        return to_response(saved)

    async def deposer_preuve(
        self,
        livreur_id: UUID,
        colis_id: UUID,
        fichier: UploadFile,
    ) -> ColisResponse:
        colis = self._get_or_404(colis_id)
        self._require_assigned_livreur(colis, livreur_id)

        if colis.statut != StatutColis.EN_TRANSIT.value:
            raise ColisConflitException(
                "La preuve de livraison ne peut être déposée qu'au statut EN_TRANSIT."
            )

        content = await fichier.read(MAX_PROOF_SIZE_BYTES + 1)
        if not content or len(content) > MAX_PROOF_SIZE_BYTES:
            raise ColisRegleMetierException(
                "Fichier invalide : taille comprise entre 1 octet et 5 Mo requise."
            )

        ext = _detect_proof_extension(fichier.content_type, content)
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        new_path = UPLOAD_DIR / f"{colis.id}_{uuid4().hex}{ext}"
        old_path = Path(colis.chemin_preuve_livraison) if colis.chemin_preuve_livraison else None

        new_path.write_bytes(content)
        try:
            updated = self.repo.update(colis, {"chemin_preuve_livraison": str(new_path)})
        except Exception:
            new_path.unlink(missing_ok=True)
            raise

        if old_path is not None and old_path != new_path:
            old_path.unlink(missing_ok=True)

        return to_response(updated)

    def historique(self, colis_id: UUID) -> list[HistoriqueResponse]:
        self._get_or_404(colis_id)
        return self.historique_service.lister_par_colis(colis_id)

    def suivre(self, numero_suivi: str) -> SuiviColisResponse:
        colis = self.repo.get_by_numero_suivi(numero_suivi.strip())
        if colis is None:
            raise ColisIntrouvableException(numero_suivi)
        return to_suivi_response(colis)
