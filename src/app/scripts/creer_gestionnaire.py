import argparse
import getpass
import sys

from pydantic import EmailStr, TypeAdapter, ValidationError

from app.core.database import SessionLocal
from app.core.security import MAX_PASSWORD_BYTES
from app.modules.clients.models import ClientExpediteur  # noqa: F401
from app.modules.colis.models import Colis  # noqa: F401
from app.modules.destinataires.models import Destinataire  # noqa: F401
from app.modules.historiques.models import HistoriqueLivraison  # noqa: F401
from app.modules.livreurs.models import Livreur  # noqa: F401
from app.modules.utilisateurs.exceptions import EmailDejaUtiliseException
from app.modules.utilisateurs.repository import UtilisateurRepository
from app.modules.utilisateurs.service_impl import UtilisateurServiceImpl
from app.modules.zones.models import Zone  # noqa: F401


def read_password() -> str:
    password = getpass.getpass("Mot de passe : ")
    confirmation = getpass.getpass("Confirmer le mot de passe : ")

    if password != confirmation:
        raise ValueError("Les mots de passe ne correspondent pas.")

    if len(password) < 8:
        raise ValueError("Le mot de passe doit contenir au moins 8 caractères.")

    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError(
            f"Le mot de passe ne peut pas dépasser {MAX_PASSWORD_BYTES} octets."
        )

    return password


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Créer le premier compte gestionnaire SmartLogi."
    )
    parser.add_argument("--email", required=True)
    parser.add_argument("--nom", default=None)
    parser.add_argument("--prenom", default=None)
    parser.add_argument("--telephone", default=None)
    parser.add_argument("--adresse", default=None)
    args = parser.parse_args()

    try:
        email = str(TypeAdapter(EmailStr).validate_python(args.email))
        password = read_password()
    except (ValidationError, ValueError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        raise SystemExit(1)

    db = SessionLocal()
    try:
        service = UtilisateurServiceImpl(UtilisateurRepository(db))
        service.creer_gestionnaire(
            email,
            password,
            nom=args.nom,
            prenom=args.prenom,
            telephone=args.telephone,
            adresse=args.adresse,
        )
    except EmailDejaUtiliseException as exc:
        print(f"Erreur : {exc.message}", file=sys.stderr)
        raise SystemExit(1)
    finally:
        db.close()

    print("Gestionnaire créé avec succès.")


if __name__ == "__main__":
    main()
