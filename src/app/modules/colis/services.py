from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import UploadFile
from sqlalchemy.exc import IntegrityError

from app.core import (
    AccessDeniedException,
    BusinessRuleException,
    ConflictException,
    NotFoundException,
    PrioriteEnum,
    StatutEnum,
)
from app.core.authorization import CurrentUser
from app.core.enum import UserRole
from app.core.pagination import PaginationResponse
from app.modules.historiquelivraison.schemas import HistoriqueLivraisonResponse

from .model import Colis
from .repository import ColisRepo
from .schemas import (
    ColisCreate,
    ColisResponse,
    ColisUpdate,
    EtapeSuiviResponse,
    StatutTransitionRequest,
    SuiviColisResponse,
)

_LIFECYCLE_ORDER: tuple[StatutEnum, ...] = (
    StatutEnum.CREE,
    StatutEnum.COLLECTE,
    StatutEnum.EN_STOCK,
    StatutEnum.EN_TRANSIT,
    StatutEnum.LIVRE,
)
_NEXT_STATUS: dict[StatutEnum, StatutEnum] = dict(
    zip(_LIFECYCLE_ORDER, _LIFECYCLE_ORDER[1:])
)
_ASSIGNABLE_STATUSES = frozenset({
    StatutEnum.CREE,
    StatutEnum.COLLECTE,
    StatutEnum.EN_STOCK,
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
    raise BusinessRuleException(
        "Invalid proof file: only JPEG, PNG, or PDF files up to 5 MB are allowed."
    )


class ColisService:
    def __init__(self, repo: ColisRepo) -> None:
        self.repo = repo

    def _get_or_404(self, colis_id: UUID) -> Colis:
        colis = self.repo.get_by_id(colis_id)
        if colis is None:
            raise NotFoundException(f"There is no colis with this id: {colis_id}")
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

    def _require_assigned_livreur(self, colis: Colis, current_user: CurrentUser) -> None:
        if colis.id_livreur is None:
            raise ConflictException(
                "A delivery person must be assigned to this parcel first."
            )
        if current_user.role != UserRole.DELIVERY_PERSON:
            raise AccessDeniedException(
                "Only the assigned delivery person can perform this action."
            )
        livreur = self.repo.get_livreur_by_user_id(current_user.id)
        if livreur is None or livreur.id != colis.id_livreur:
            raise AccessDeniedException(
                "You are not the delivery person assigned to this parcel."
            )

    def suivre(self, numero_suivi: str) -> SuiviColisResponse:
        colis = self.repo.get_by_numero_suivi(numero_suivi.strip())
        if colis is None:
            raise NotFoundException(f"Aucun colis trouve avec le numero: {numero_suivi}")

        historiques = sorted(colis.historiques, key=lambda h: h.date_changement)
        return SuiviColisResponse(
            numero_suivi=colis.numero_suivi,
            statut=colis.statut,
            priorite=colis.priorite,
            ville_destination=colis.ville_destination,
            date_creation=colis.date_creation,
            historique=[EtapeSuiviResponse.model_validate(h) for h in historiques],
        )

    def create_colis(
        self,
        colis_data: ColisCreate,
        current_user: CurrentUser,
    ) -> ColisResponse:
        if current_user.role == UserRole.CLIENT:
            client = self.repo.get_client_by_user_id(current_user.id)
            if client is None:
                raise NotFoundException("Client profile not found.")
            if (
                colis_data.id_client_expediteur is not None
                and colis_data.id_client_expediteur != client.id
            ):
                raise AccessDeniedException(
                    "Clients can only create parcels for their own account."
                )
            client_id = client.id
        elif current_user.role == UserRole.MANAGER:
            if colis_data.id_client_expediteur is None:
                raise BusinessRuleException(
                    "id_client_expediteur is required when a manager creates a parcel."
                )
            if self.repo.get_client(colis_data.id_client_expediteur) is None:
                raise NotFoundException(
                    f"There is no client expediteur with this id: {colis_data.id_client_expediteur}"
                )
            client_id = colis_data.id_client_expediteur
        else:
            raise AccessDeniedException("Only managers and clients can create parcels.")

        if self.repo.get_destinataire(colis_data.id_destinataire) is None:
            raise NotFoundException(
                f"There is no destinataire with this id: {colis_data.id_destinataire}"
            )
        if self.repo.get_zone(colis_data.id_zone) is None:
            raise NotFoundException(f"There is no zone with this id: {colis_data.id_zone}")

        for _ in range(3):
            colis = Colis(
                numero_suivi=self._generate_numero_suivi(),
                description=colis_data.description,
                poids=colis_data.poids,
                statut=StatutEnum.CREE.value,
                priorite=colis_data.priorite.value,
                ville_destination=colis_data.ville_destination,
                id_client_expediteur=client_id,
                id_destinataire=colis_data.id_destinataire,
                id_zone=colis_data.id_zone,
                id_livreur=None,
            )
            try:
                saved = self.repo.save_with_historique(
                    colis,
                    statut=StatutEnum.CREE.value,
                    commentaire="Creation du colis",
                )
                return ColisResponse.model_validate(saved)
            except IntegrityError:
                continue

        raise ConflictException("Could not generate a unique tracking number.")

    def get_all_colis(
        self,
        *,
        query: str | None = None,
        priorite: PrioriteEnum | None = None,
        statut: StatutEnum | None = None,
        zone_id: UUID | None = None,
        ville: str | None = None,
        livreur_id: UUID | None = None,
        client_id: UUID | None = None,
        sort_by: str = "date_creation",
        order: str = "asc",
        page: int = 1,
        page_size: int = 10,
    ) -> PaginationResponse[ColisResponse]:
        result = self.repo.list_colis(
            query=query,
            priorite=priorite,
            statut=statut,
            zone_id=zone_id,
            ville=ville,
            livreur_id=livreur_id,
            client_id=client_id,
            sort_by=sort_by,
            order=order,
            page=page,
            page_size=page_size,
        )
        return result.to_schema(ColisResponse)

    def get_colis_by_id(self, colis_id: UUID) -> ColisResponse:
        return ColisResponse.model_validate(self._get_or_404(colis_id))

    def get_historique(self, colis_id: UUID) -> list[HistoriqueLivraisonResponse]:
        self._get_or_404(colis_id)
        return [
            HistoriqueLivraisonResponse.model_validate(item)
            for item in self.repo.get_historiques(colis_id)
        ]

    def update_colis(self, colis_id: UUID, colis_update: ColisUpdate) -> ColisResponse:
        colis = self._get_or_404(colis_id)
        if colis.statut == StatutEnum.LIVRE.value:
            raise ConflictException("A delivered parcel can no longer be modified.")

        data = colis_update.model_dump(exclude_unset=True)
        if not data:
            return ColisResponse.model_validate(colis)

        restricted_changes = _CREE_ONLY_FIELDS.intersection(data.keys())
        if restricted_changes and colis.statut != StatutEnum.CREE.value:
            raise ConflictException(
                "Only priority can be modified once the parcel is no longer in CREE status."
            )

        if "id_destinataire" in data and data["id_destinataire"] is not None:
            if self.repo.get_destinataire(data["id_destinataire"]) is None:
                raise NotFoundException(
                    f"There is no destinataire with this id: {data['id_destinataire']}"
                )

        zone_changed = False
        cancelled_livreur_comment: str | None = None
        if "id_zone" in data and data["id_zone"] is not None:
            new_zone_id = data["id_zone"]
            if self.repo.get_zone(new_zone_id) is None:
                raise NotFoundException(f"There is no zone with this id: {new_zone_id}")
            if new_zone_id != colis.id_zone:
                zone_changed = True
                if colis.id_livreur is not None:
                    prev_livreur = self.repo.get_livreur(colis.id_livreur)
                    livreur_label = (
                        f"{prev_livreur.name} {prev_livreur.last_name}"
                        if prev_livreur is not None
                        else str(colis.id_livreur)
                    )
                    cancelled_livreur_comment = (
                        f"Annulation de l'affectation du livreur {livreur_label} "
                        f"(statut: {colis.statut}) suite au changement de zone."
                    )
                    colis.id_livreur = None

        if "priorite" in data and data["priorite"] is not None:
            data["priorite"] = data["priorite"].value

        for key, value in data.items():
            setattr(colis, key, value)

        if zone_changed and cancelled_livreur_comment is not None:
            saved = self.repo.save_with_historique(
                colis,
                statut=colis.statut,
                commentaire=cancelled_livreur_comment,
            )
            return ColisResponse.model_validate(saved)

        return ColisResponse.model_validate(self.repo.update(colis, {}))

    def affecter_livreur(self, colis_id: UUID, livreur_id: UUID) -> ColisResponse:
        colis = self._get_or_404(colis_id)
        if StatutEnum(colis.statut) not in _ASSIGNABLE_STATUSES:
            raise ConflictException(
                "Delivery person assignment is only allowed for CREE, COLLECTE, or EN_STOCK parcels."
            )

        livreur = self.repo.get_livreur(livreur_id)
        if livreur is None:
            raise NotFoundException(f"There is no livreur with this id: {livreur_id}")

        if livreur.zone_id != colis.id_zone:
            raise BusinessRuleException(
                "The delivery person does not belong to the parcel's zone."
            )

        colis.id_livreur = livreur.id
        commentaire = (
            f"Affectation au livreur {livreur.name} {livreur.last_name} "
            f"(statut: {colis.statut})."
        )
        saved = self.repo.save_with_historique(
            colis,
            statut=colis.statut,
            commentaire=commentaire,
        )
        return ColisResponse.model_validate(saved)

    def changer_statut(
        self,
        colis_id: UUID,
        transition: StatutTransitionRequest,
        current_user: CurrentUser,
    ) -> ColisResponse:
        colis = self._get_or_404(colis_id)
        self._require_assigned_livreur(colis, current_user)

        current_statut = StatutEnum(colis.statut)
        expected_next = _NEXT_STATUS.get(current_statut)
        if expected_next is None or transition.statut != expected_next:
            raise ConflictException(
                f"Invalid status transition from {current_statut.value} to {transition.statut.value}."
            )

        if transition.statut == StatutEnum.LIVRE and not colis.chemin_preuve_livraison:
            raise BusinessRuleException(
                "A proof of delivery must be uploaded before marking the parcel as LIVRE."
            )

        colis.statut = transition.statut.value
        saved = self.repo.save_with_historique(
            colis,
            statut=colis.statut,
            commentaire=transition.commentaire,
        )
        return ColisResponse.model_validate(saved)

    async def deposer_preuve(
        self,
        colis_id: UUID,
        fichier: UploadFile,
        current_user: CurrentUser,
    ) -> ColisResponse:
        colis = self._get_or_404(colis_id)
        self._require_assigned_livreur(colis, current_user)

        if colis.statut != StatutEnum.EN_TRANSIT.value:
            raise ConflictException(
                "Proof of delivery can only be uploaded when the parcel is EN_TRANSIT."
            )

        content = await fichier.read(MAX_PROOF_SIZE_BYTES + 1)
        if not content or len(content) > MAX_PROOF_SIZE_BYTES:
            raise BusinessRuleException(
                "Invalid proof file: file must be non-empty and at most 5 MB."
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

        return ColisResponse.model_validate(updated)

    def delete_colis(self, colis_id: UUID) -> None:
        colis = self._get_or_404(colis_id)
        if colis.statut != StatutEnum.CREE.value:
            raise ConflictException("Only parcels in CREE status can be deleted.")
        self.repo.delete(colis)
