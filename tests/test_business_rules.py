import os
import pathlib
import shutil
import unittest
import uuid

os.environ.setdefault("APP_NAME", "SmartLogi SDMS Test")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-unit-tests-only")
os.environ["GROQ_API_KEY"] = ""

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.enums import RoleUtilisateur
from app.core.security import decode_access_token, hash_password
from app.main import app
from app.modules.clients.models import ClientExpediteur
from app.modules.destinataires.models import Destinataire
from app.modules.historiques.models import HistoriqueLivraison
from app.modules.utilisateurs.models import Utilisateur


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


class TestSmartLogiSDMS(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        self.session_factory = sessionmaker(bind=self.engine)
        Base.metadata.create_all(bind=self.engine)

        def override_get_db():
            db = self.session_factory()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)

        with self.session_factory() as db:
            mgr = Utilisateur(
                email="admin@smartlogi.ma",
                mot_de_passe_hash=hash_password("manager123"),
                role=RoleUtilisateur.GESTIONNAIRE,
            )
            db.add(mgr)
            db.commit()
            db.refresh(mgr)
            self.mgr_id = str(mgr.id)

        login_resp = self.client.post(
            "/auth/login",
            data={"username": "admin@smartlogi.ma", "password": "manager123"},
        )
        self.assertEqual(login_resp.status_code, 200)
        self.mgr_token = login_resp.json()["access_token"]
        self.mgr_h = _headers(self.mgr_token)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        self.engine.dispose()
        shutil.rmtree("uploads", ignore_errors=True)

    def _login(self, email: str, password: str) -> tuple[str, dict[str, str]]:
        r = self.client.post("/auth/login", data={"username": email, "password": password})
        self.assertEqual(r.status_code, 200, r.text)
        token = r.json()["access_token"]
        return token, _headers(token)

    def test_auth_security_and_deleted_account_jwt(self) -> None:
        # Unknown token -> 401
        self.assertEqual(self.client.get("/zones").status_code, 401)
        self.assertEqual(self.client.get("/auth/me").status_code, 401)

        # Wrong email and wrong password return the exact same message
        bad_email = self.client.post(
            "/auth/login",
            data={"username": "inconnu@smartlogi.ma", "password": "password123"},
        )
        bad_pw = self.client.post(
            "/auth/login",
            data={"username": "admin@smartlogi.ma", "password": "wrongpassword"},
        )
        self.assertEqual(bad_email.status_code, 401)
        self.assertEqual(bad_pw.status_code, 401)
        self.assertEqual(bad_email.json()["detail"], bad_pw.json()["detail"])
        self.assertEqual(bad_email.json()["detail"], "Email ou mot de passe incorrect")

        # JWT contains sub, role, iat, exp
        payload = decode_access_token(self.mgr_token)
        self.assertIsNotNone(payload)
        self.assertEqual(payload["sub"], self.mgr_id)
        self.assertEqual(payload["role"], "GESTIONNAIRE")
        self.assertIn("iat", payload)
        self.assertIn("exp", payload)

        # /auth/me never exposes mot_de_passe_hash
        me = self.client.get("/auth/me", headers=self.mgr_h)
        self.assertEqual(me.status_code, 200)
        self.assertNotIn("mot_de_passe_hash", me.json())

        # Manager cannot delete own account
        self.assertEqual(
            self.client.delete(f"/utilisateurs/{self.mgr_id}", headers=self.mgr_h).status_code,
            409,
        )

        # Second manager account deleted -> its JWT is rejected immediately (401)
        with self.session_factory() as db:
            u2 = Utilisateur(
                email="admin2@smartlogi.ma",
                mot_de_passe_hash=hash_password("password123"),
                role=RoleUtilisateur.GESTIONNAIRE,
            )
            db.add(u2)
            db.commit()
            db.refresh(u2)
            u2_id = str(u2.id)
        _, u2_h = self._login("admin2@smartlogi.ma", "password123")
        self.assertEqual(self.client.get("/auth/me", headers=u2_h).status_code, 200)
        self.assertEqual(
            self.client.delete(f"/utilisateurs/{u2_id}", headers=self.mgr_h).status_code,
            204,
        )
        self.assertEqual(self.client.get("/auth/me", headers=u2_h).status_code, 401)

        # Public POST /utilisateurs forbids role / link overrides -> 422
        base_payload = {
            "nom": "Test",
            "prenom": "User",
            "email": "bad@smartlogi.ma",
            "telephone": "0611111111",
            "adresse": "Casa",
            "mot_de_passe": "password123",
        }
        self.assertEqual(
            self.client.post(
                "/utilisateurs",
                json={**base_payload, "role": "GESTIONNAIRE"},
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.post(
                "/utilisateurs",
                json={**base_payload, "role": "LIVREUR"},
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.post(
                "/utilisateurs",
                json={**base_payload, "role": "CLIENT"},
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.post(
                "/utilisateurs",
                json={**base_payload, "id_livreur": str(uuid.uuid4())},
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.post(
                "/utilisateurs",
                json={**base_payload, "id_client_expediteur": str(uuid.uuid4())},
            ).status_code,
            422,
        )
        # > 72 bytes UTF-8 password -> 422
        self.assertEqual(
            self.client.post(
                "/utilisateurs",
                json={
                    **base_payload,
                    "email": "longpw@smartlogi.ma",
                    "mot_de_passe": "é" * 40,
                },
            ).status_code,
            422,
        )
        # Duplicate email (case-insensitive) -> 409
        self.assertEqual(
            self.client.post(
                "/utilisateurs",
                json={**base_payload, "email": "ADMIN@SMARTLOGI.MA"},
            ).status_code,
            409,
        )

        # Manager-only /utilisateurs endpoints stay protected without auth
        self.assertEqual(self.client.get("/utilisateurs").status_code, 401)
        self.assertEqual(self.client.get(f"/utilisateurs/{self.mgr_id}").status_code, 401)
        self.assertEqual(self.client.delete(f"/utilisateurs/{self.mgr_id}").status_code, 401)

    def test_full_workflow_rbac_and_client_sender_recipient(self) -> None:
        # 1. Zones CRUD + unique code_postal
        z1 = self.client.post(
            "/zones",
            json={"nom": "Casablanca Centre", "code_postal": "20000"},
            headers=self.mgr_h,
        )
        self.assertEqual(z1.status_code, 201)
        z1_id = z1.json()["id"]
        self.assertEqual(
            self.client.post(
                "/zones",
                json={"nom": "Casablanca Autre", "code_postal": "20000"},
                headers=self.mgr_h,
            ).status_code,
            409,
        )
        z2_id = self.client.post(
            "/zones",
            json={"nom": "Rabat Agdal", "code_postal": "10090"},
            headers=self.mgr_h,
        ).json()["id"]

        # 2. Users self-register publicly as CLIENT (saved ONLY in utilisateurs, NOT client_expediteurs/destinataires)
        u_c1 = self.client.post(
            "/utilisateurs",
            json={
                "nom": "Alaoui",
                "prenom": "Sara",
                "email": "sara@test.ma",
                "telephone": "0611111111",
                "adresse": "Casa Rue 1",
                "mot_de_passe": "password123",
            },
        )
        self.assertEqual(u_c1.status_code, 201, u_c1.text)
        self.assertEqual(u_c1.json()["role"], "CLIENT")
        self.assertEqual(u_c1.json()["nom"], "Alaoui")
        self.assertNotIn("id_client_expediteur", u_c1.json())
        self.assertNotIn("mot_de_passe_hash", u_c1.json())
        u_c1_id = u_c1.json()["id"]

        # Duplicate client email -> 409
        self.assertEqual(
            self.client.post(
                "/utilisateurs",
                json={
                    "nom": "Alaoui",
                    "prenom": "Sara",
                    "email": "sara@test.ma",
                    "telephone": "0611111111",
                    "adresse": "Casa Rue 1",
                    "mot_de_passe": "password123",
                },
            ).status_code,
            409,
        )

        u_c2 = self.client.post(
            "/utilisateurs",
            json={
                "nom": "Fassi",
                "prenom": "Nadia",
                "email": "nadia@test.ma",
                "telephone": "0622222222",
                "adresse": "Rabat Rue 2",
                "mot_de_passe": "password123",
            },
        )
        self.assertEqual(u_c2.status_code, 201, u_c2.text)
        self.assertNotIn("id_client_expediteur", u_c2.json())
        u_c2_id = u_c2.json()["id"]

        # Neither client_expediteurs nor destinataires has rows for registered users yet
        with self.session_factory() as db:
            self.assertEqual(list(db.scalars(select(ClientExpediteur)).all()), [])
            self.assertEqual(list(db.scalars(select(Destinataire)).all()), [])

        # Manager creates livreurs; their accounts are seeded directly (not via public POST /utilisateurs)
        l1_id = self.client.post(
            "/livreurs",
            json={
                "nom": "Berrada",
                "prenom": "Karim",
                "telephone": "0633333333",
                "vehicule": "Moto",
                "id_zone": z1_id,
            },
            headers=self.mgr_h,
        ).json()["id"]
        l2_id = self.client.post(
            "/livreurs",
            json={
                "nom": "Tazi",
                "prenom": "Omar",
                "telephone": "0644444444",
                "vehicule": "Van",
                "id_zone": z2_id,
            },
            headers=self.mgr_h,
        ).json()["id"]

        with self.session_factory() as db:
            u_l1 = Utilisateur(
                nom="Berrada",
                prenom="Karim",
                email="karim@test.ma",
                telephone="0633333333",
                adresse="Casa",
                mot_de_passe_hash=hash_password("password123"),
                role=RoleUtilisateur.LIVREUR,
                id_livreur=uuid.UUID(l1_id),
            )
            u_l2 = Utilisateur(
                nom="Tazi",
                prenom="Omar",
                email="omar@test.ma",
                telephone="0644444444",
                adresse="Rabat",
                mot_de_passe_hash=hash_password("password123"),
                role=RoleUtilisateur.LIVREUR,
                id_livreur=uuid.UUID(l2_id),
            )
            db.add_all([u_l1, u_l2])
            db.commit()
            db.refresh(u_l1)
            u_l1_id = str(u_l1.id)

        # Cannot delete livreur linked to an account -> 409
        self.assertEqual(
            self.client.delete(f"/livreurs/{l1_id}", headers=self.mgr_h).status_code, 409
        )

        # Filter /utilisateurs by role
        self.assertEqual(
            self.client.get("/utilisateurs?role=LIVREUR", headers=self.mgr_h).json()["total"],
            2,
        )

        _, c1_h = self._login("sara@test.ma", "password123")
        _, c2_h = self._login("nadia@test.ma", "password123")
        _, l1_h = self._login("karim@test.ma", "password123")
        _, l2_h = self._login("omar@test.ma", "password123")

        # 4. RBAC hierarchy (GESTIONNAIRE > LIVREUR > CLIENT) & own-profile checks
        self.assertEqual(self.client.get("/zones", headers=c1_h).status_code, 200)
        self.assertEqual(self.client.get(f"/zones/{z1_id}", headers=c1_h).status_code, 200)
        self.assertEqual(
            self.client.post(
                "/zones",
                json={"nom": "Fes Centre", "code_postal": "30000"},
                headers=c1_h,
            ).status_code,
            403,
        )
        # LIVREUR inherits CLIENT permissions
        self.assertEqual(self.client.get("/zones", headers=l1_h).status_code, 200)
        self.assertEqual(self.client.get(f"/zones/{z1_id}", headers=l1_h).status_code, 200)
        # Manager-only routes stay forbidden to LIVREUR and CLIENT
        self.assertEqual(self.client.get("/clients", headers=l1_h).status_code, 403)
        self.assertEqual(self.client.get("/utilisateurs", headers=l1_h).status_code, 403)
        self.assertEqual(
            self.client.get(f"/livreurs/{l2_id}/colis", headers=l1_h).status_code, 403
        )
        self.assertEqual(
            self.client.get(f"/livreurs/{l2_id}/colis/disponibles", headers=l1_h).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(f"/livreurs/{l1_id}/colis/disponibles", headers=c1_h).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(f"/utilisateurs/{u_c2_id}/colis", headers=c1_h).status_code, 403
        )
        self.assertEqual(
            self.client.post(
                f"/utilisateurs/{u_c2_id}/colis",
                json={
                    "description": "X",
                    "poids": "1.00",
                    "priorite": "NORMALE",
                    "ville_destination": "Casa",
                    "id_destinataire": u_c1_id,
                    "id_zone": z1_id,
                },
                headers=c1_h,
            ).status_code,
            403,
        )
        # GESTIONNAIRE can access any user / livreur route
        self.assertEqual(
            self.client.get(f"/utilisateurs/{u_c1_id}/colis", headers=self.mgr_h).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(f"/livreurs/{l1_id}/colis", headers=self.mgr_h).status_code, 200
        )
        self.assertEqual(self.client.get("/destinataires", headers=c1_h).status_code, 403)
        self.assertEqual(self.client.get("/utilisateurs", headers=c1_h).status_code, 403)
        self.assertEqual(self.client.get(f"/utilisateurs/{u_c1_id}", headers=c1_h).status_code, 403)
        self.assertEqual(self.client.delete(f"/utilisateurs/{u_c2_id}", headers=c1_h).status_code, 403)

        # Client creates an external recipient via POST /destinataires (no user account)
        ext_dest_id = self.client.post(
            "/destinataires",
            json={
                "nom": "Benjelloun",
                "prenom": "Amine",
                "email": "amine@test.ma",
                "telephone": "0655555555",
                "adresse": "Casa Maarif",
            },
            headers=c1_h,
        ).json()["id"]

        # Recipient without user account -> 422 and NO client_expediteurs created for Sara
        self.assertEqual(
            self.client.post(
                "/colis",
                json={
                    "description": "Colis sans compte destinataire",
                    "poids": "2.00",
                    "priorite": "NORMALE",
                    "ville_destination": "Casablanca",
                    "id_destinataire": ext_dest_id,
                    "id_zone": z1_id,
                },
                headers=c1_h,
            ).status_code,
            422,
        )
        # Non-existent recipient/zone -> 404 and NO client_expediteurs created for Sara
        self.assertEqual(
            self.client.post(
                "/colis",
                json={
                    "description": "Colis inexistant",
                    "poids": "2.00",
                    "priorite": "NORMALE",
                    "ville_destination": "Casablanca",
                    "id_destinataire": str(uuid.uuid4()),
                    "id_zone": z1_id,
                },
                headers=c1_h,
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                "/colis",
                json={
                    "description": "Zone inexistante",
                    "poids": "2.00",
                    "priorite": "NORMALE",
                    "ville_destination": "Casablanca",
                    "id_destinataire": u_c2_id,
                    "id_zone": str(uuid.uuid4()),
                },
                headers=c1_h,
            ).status_code,
            404,
        )
        with self.session_factory() as db:
            self.assertEqual(list(db.scalars(select(ClientExpediteur)).all()), [])
            self.assertEqual(len(list(db.scalars(select(Destinataire)).all())), 1)  # ext_dest only

        # Manager without profile fields cannot create parcel as sender -> 422
        self.assertEqual(
            self.client.post(
                "/colis",
                json={
                    "description": "Par gestionnaire sans profil",
                    "poids": "1.00",
                    "priorite": "NORMALE",
                    "ville_destination": "Casa",
                    "id_destinataire": u_c2_id,
                    "id_zone": z1_id,
                },
                headers=self.mgr_h,
            ).status_code,
            422,
        )

        # 5. Sara sends colis1 to Nadia (using Nadia's utilisateur ID!)
        r1 = self.client.post(
            "/colis",
            json={
                "description": "PC Portable",
                "poids": "5.00",
                "priorite": "HAUTE",
                "ville_destination": "Casablanca",
                "id_destinataire": u_c2_id,
                "id_zone": z1_id,
            },
            headers=c1_h,
        )
        self.assertEqual(r1.status_code, 201, r1.text)
        colis_id = r1.json()["id"]
        self.assertIsNone(r1.json()["id_livreur"])
        c1_id = r1.json()["id_client_expediteur"]
        nadia_dest_id = r1.json()["id_destinataire"]
        numero = r1.json()["numero_suivi"]
        self.assertTrue(numero.endswith("-000001"))

        # Check DB: Sara is in client_expediteurs (Nadia is NOT); Nadia is in destinataires (Sara is NOT)
        with self.session_factory() as db:
            clients_rows = list(db.scalars(select(ClientExpediteur)).all())
            dest_rows = [
                d for d in db.scalars(select(Destinataire)).all() if d.id_utilisateur is not None
            ]
            self.assertEqual([c.email for c in clients_rows], ["sara@test.ma"])
            self.assertEqual([d.email for d in dest_rows], ["nadia@test.ma"])

        # Cannot delete client linked to an account -> 409
        self.assertEqual(
            self.client.delete(f"/clients/{c1_id}", headers=self.mgr_h).status_code, 409
        )

        # Nadia (not yet in client_expediteurs!) can already view her received parcel via /colis/mes-colis
        nadia_received = self.client.get("/colis/mes-colis?role=recipient", headers=c2_h)
        self.assertEqual(nadia_received.status_code, 200)
        self.assertEqual([c["id"] for c in nadia_received.json()["data"]], [colis_id])
        self.assertEqual(
            self.client.get("/colis/mes-colis?role=sender", headers=c2_h).json()["total"],
            0,
        )

        # Updating colis to a recipient without user account -> 422
        self.assertEqual(
            self.client.patch(
                f"/colis/{colis_id}",
                json={"id_destinataire": ext_dest_id},
                headers=self.mgr_h,
            ).status_code,
            422,
        )

        # Nadia sends colis2 to Sara (using Sara's utilisateur ID via /utilisateurs/{id}/colis)
        r2 = self.client.post(
            f"/utilisateurs/{u_c2_id}/colis",
            json={
                "description": "Livre",
                "poids": "1.20",
                "priorite": "BASSE",
                "ville_destination": "Rabat",
                "id_destinataire": u_c1_id,
                "id_zone": z2_id,
            },
            headers=c2_h,
        )
        self.assertEqual(r2.status_code, 201, r2.text)
        colis2_id = r2.json()["id"]
        c2_id = r2.json()["id_client_expediteur"]
        self.assertNotEqual(c1_id, c2_id)

        # Now both Sara and Nadia exist in client_expediteurs & destinataires (linked via id_utilisateur)
        with self.session_factory() as db:
            clients_emails = sorted(
                c.email for c in db.scalars(select(ClientExpediteur)).all()
            )
            dest_emails = sorted(
                d.email
                for d in db.scalars(select(Destinataire)).all()
                if d.id_utilisateur is not None
            )
            self.assertEqual(clients_emails, ["nadia@test.ma", "sara@test.ma"])
            self.assertEqual(dest_emails, ["nadia@test.ma", "sara@test.ma"])

        # Sending another colis creates a NEW client_expediteurs row for Sara and a NEW destinataires row for Nadia (1-to-many)
        r_many = self.client.post(
            "/colis",
            json={
                "description": "Chargeur",
                "poids": "0.50",
                "priorite": "NORMALE",
                "ville_destination": "Casablanca",
                "id_destinataire": u_c2_id,
                "id_zone": z1_id,
            },
            headers=c1_h,
        )
        self.assertEqual(r_many.status_code, 201)
        self.assertNotEqual(r_many.json()["id_destinataire"], nadia_dest_id)
        self.assertNotEqual(r_many.json()["id_client_expediteur"], c1_id)
        with self.session_factory() as db:
            sara_clients = list(
                db.scalars(
                    select(ClientExpediteur).where(
                        ClientExpediteur.id_utilisateur == uuid.UUID(u_c1_id)
                    )
                ).all()
            )
            nadia_dests = list(
                db.scalars(
                    select(Destinataire).where(
                        Destinataire.id_utilisateur == uuid.UUID(u_c2_id)
                    )
                ).all()
            )
            self.assertEqual(len(sara_clients), 2)
            self.assertEqual(len(nadia_dests), 2)

        # /colis/mes-colis & /utilisateurs/{id}/colis aggregate across all client_expediteurs/destinataires rows
        self.assertEqual(
            self.client.get("/colis/mes-colis?role=sender", headers=c1_h).json()["total"],
            2,
        )
        self.assertEqual(
            self.client.get("/colis/mes-colis?role=recipient", headers=c2_h).json()["total"],
            2,
        )
        self.assertEqual(
            self.client.delete(
                f"/colis/{r_many.json()['id']}", headers=self.mgr_h
            ).status_code,
            204,
        )

        # Livreur sees only unassigned CREE colis in their own zone via /disponibles
        disp_l1 = self.client.get(
            f"/livreurs/{l1_id}/colis/disponibles", headers=l1_h
        )
        self.assertEqual(disp_l1.status_code, 200)
        self.assertEqual([c["id"] for c in disp_l1.json()["data"]], [colis_id])
        disp_l2_by_mgr = self.client.get(
            f"/livreurs/{l2_id}/colis/disponibles", headers=self.mgr_h
        )
        self.assertEqual(disp_l2_by_mgr.status_code, 200)
        self.assertEqual([c["id"] for c in disp_l2_by_mgr.json()["data"]], [colis2_id])

        # role=all / sender / recipient filter on /colis/mes-colis and /clients/{id}/colis
        self.assertEqual(
            self.client.get("/colis/mes-colis?role=all", headers=c1_h).json()["total"],
            2,
        )
        self.assertEqual(
            self.client.get(f"/clients/{c1_id}/colis?role=all", headers=c1_h).json()["total"],
            2,
        )
        self.assertEqual(
            self.client.get(f"/clients/{c1_id}/colis?role=all", headers=self.mgr_h).json()["total"],
            2,
        )
        self.assertEqual(
            [
                c["id"]
                for c in self.client.get(
                    f"/clients/{c1_id}/colis?role=sender", headers=c1_h
                ).json()["data"]
            ],
            [colis_id],
        )
        self.assertEqual(
            [
                c["id"]
                for c in self.client.get(
                    f"/clients/{c1_id}/colis?role=recipient", headers=c1_h
                ).json()["data"]
            ],
            [colis2_id],
        )

        # Sorting & search
        sorted_asc = self.client.get(
            "/colis?sort_by=poids&order=asc", headers=self.mgr_h
        ).json()["data"]
        self.assertEqual([c["poids"] for c in sorted_asc], ["1.20", "5.00"])
        self.assertEqual(
            self.client.get("/clients?query=alaoui", headers=self.mgr_h).json()["total"], 2
        )
        self.assertEqual(
            self.client.get("/livreurs?query=moto", headers=self.mgr_h).json()["total"], 1
        )

        # Cannot delete zone with livreurs -> 409
        self.assertEqual(
            self.client.delete(f"/zones/{z1_id}", headers=self.mgr_h).status_code, 409
        )
        # Cannot delete recipient with colis -> 409
        self.assertEqual(
            self.client.delete(f"/destinataires/{nadia_dest_id}", headers=self.mgr_h).status_code,
            409,
        )
        # External recipient with no colis CAN be deleted
        self.assertEqual(
            self.client.delete(f"/destinataires/{ext_dest_id}", headers=self.mgr_h).status_code,
            204,
        )

        # Read-only historiques
        self.assertEqual(
            self.client.post("/historiques-livraisons", json={}, headers=self.mgr_h).status_code,
            405,
        )

        # 6. Assignment, zone change cancellation, lifecycle, proof upload
        self.assertEqual(
            self.client.post(
                f"/colis/{colis_id}/affecter",
                json={"id_livreur": l2_id},
                headers=self.mgr_h,
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.post(
                f"/colis/{colis_id}/affecter",
                json={"id_livreur": l1_id},
                headers=self.mgr_h,
            ).status_code,
            200,
        )
        # Once assigned, colis1 is no longer listed in /disponibles
        self.assertEqual(
            self.client.get(
                f"/livreurs/{l1_id}/colis/disponibles", headers=l1_h
            ).json()["total"],
            0,
        )

        # Cannot delete livreur account while holding undelivered parcel -> 409
        self.assertEqual(
            self.client.delete(f"/utilisateurs/{u_l1_id}", headers=self.mgr_h).status_code,
            409,
        )
        # Cannot change livreur zone with undelivered parcel -> 409
        self.assertEqual(
            self.client.patch(
                f"/livreurs/{l1_id}", json={"id_zone": z2_id}, headers=self.mgr_h
            ).status_code,
            409,
        )

        # Zone change cancels assignment + logs history
        self.assertIsNone(
            self.client.patch(
                f"/colis/{colis_id}", json={"id_zone": z2_id}, headers=self.mgr_h
            ).json()["id_livreur"]
        )
        hist = self.client.get(f"/colis/{colis_id}/historique", headers=self.mgr_h).json()
        self.assertIn("Annulation", hist[-1]["commentaire"])

        # Reassign back to z1/l1
        self.client.patch(f"/colis/{colis_id}", json={"id_zone": z1_id}, headers=self.mgr_h)
        self.client.post(
            f"/colis/{colis_id}/affecter",
            json={"id_livreur": l1_id},
            headers=self.mgr_h,
        )

        # Wrong driver -> 403
        self.assertEqual(
            self.client.post(
                f"/livreurs/{l2_id}/colis/{colis_id}/statut",
                json={"statut": "COLLECTE"},
                headers=l2_h,
            ).status_code,
            403,
        )
        # Skip step -> 409
        self.assertEqual(
            self.client.post(
                f"/livreurs/{l1_id}/colis/{colis_id}/statut",
                json={"statut": "EN_STOCK"},
                headers=l1_h,
            ).status_code,
            409,
        )
        # Advance with secret comment
        self.assertEqual(
            self.client.post(
                f"/livreurs/{l1_id}/colis/{colis_id}/statut",
                json={"statut": "COLLECTE", "commentaire": "NOTE_INTERNE_SECRETE"},
                headers=l1_h,
            ).status_code,
            200,
        )
        # After CREE: description blocked (409), priorite allowed (200)
        self.assertEqual(
            self.client.patch(
                f"/colis/{colis_id}", json={"description": "New"}, headers=self.mgr_h
            ).status_code,
            409,
        )
        self.assertEqual(
            self.client.patch(
                f"/colis/{colis_id}", json={"priorite": "NORMALE"}, headers=self.mgr_h
            ).status_code,
            200,
        )
        # Forbidden fields in ColisUpdate -> 422
        self.assertEqual(
            self.client.patch(
                f"/colis/{colis_id}", json={"statut": "LIVRE"}, headers=self.mgr_h
            ).status_code,
            422,
        )
        # Proof outside EN_TRANSIT -> 409
        self.assertEqual(
            self.client.post(
                f"/livreurs/{l1_id}/colis/{colis_id}/preuve",
                files={"file": ("p.pdf", b"%PDF-1.4x", "application/pdf")},
                headers=l1_h,
            ).status_code,
            409,
        )
        self.client.post(
            f"/livreurs/{l1_id}/colis/{colis_id}/statut",
            json={"statut": "EN_STOCK"},
            headers=l1_h,
        )
        self.client.post(
            f"/livreurs/{l1_id}/colis/{colis_id}/statut",
            json={"statut": "EN_TRANSIT"},
            headers=l1_h,
        )
        # Cannot deliver without proof -> 422
        self.assertEqual(
            self.client.post(
                f"/livreurs/{l1_id}/colis/{colis_id}/statut",
                json={"statut": "LIVRE"},
                headers=l1_h,
            ).status_code,
            422,
        )
        # Upload PNG then replace with PDF
        up1 = self.client.post(
            f"/livreurs/{l1_id}/colis/{colis_id}/preuve",
            files={"file": ("p1.png", b"\x89PNG\r\n\x1a\nimg", "image/png")},
            headers=l1_h,
        )
        p1 = pathlib.Path(up1.json()["chemin_preuve_livraison"])
        up2 = self.client.post(
            f"/livreurs/{l1_id}/colis/{colis_id}/preuve",
            files={"file": ("p2.pdf", b"%PDF-1.4doc", "application/pdf")},
            headers=l1_h,
        )
        p2 = pathlib.Path(up2.json()["chemin_preuve_livraison"])
        self.assertTrue(p2.exists() and not p1.exists())

        # Deliver
        self.assertEqual(
            self.client.post(
                f"/livreurs/{l1_id}/colis/{colis_id}/statut",
                json={"statut": "LIVRE"},
                headers=l1_h,
            ).status_code,
            200,
        )
        # Delivered parcel is immutable
        self.assertEqual(
            self.client.patch(
                f"/colis/{colis_id}", json={"priorite": "HAUTE"}, headers=self.mgr_h
            ).status_code,
            409,
        )

        # Public tracking exposes etapes WITHOUT commentaires
        suivi = self.client.get(f"/suivi/{numero}")
        self.assertEqual(suivi.status_code, 200)
        self.assertIn("etapes", suivi.json())
        self.assertNotIn("NOTE_INTERNE_SECRETE", suivi.text)
        for etape in suivi.json()["etapes"]:
            self.assertEqual(set(etape.keys()), {"statut", "date_changement"})

        # Manager still sees full history with comments
        full_hist = self.client.get(f"/colis/{colis_id}/historique", headers=self.mgr_h)
        self.assertEqual(full_hist.status_code, 200)
        self.assertIn("NOTE_INTERNE_SECRETE", full_hist.text)

        # Now livreur has 0 undelivered parcels -> account CAN be deleted without deleting profile!
        self.assertEqual(
            self.client.delete(f"/utilisateurs/{u_l1_id}", headers=self.mgr_h).status_code,
            204,
        )
        self.assertEqual(
            self.client.get(f"/livreurs/{l1_id}", headers=self.mgr_h).status_code,
            200,
        )

        # Delete CREE parcel2 -> cascades to its history
        self.assertEqual(
            self.client.delete(f"/colis/{colis2_id}", headers=self.mgr_h).status_code,
            204,
        )
        with self.session_factory() as db:
            rows = list(
                db.scalars(
                    select(HistoriqueLivraison).where(
                        HistoriqueLivraison.id_colis == uuid.UUID(colis2_id)
                    )
                ).all()
            )
            self.assertEqual(rows, [])

        # Delete client account -> keeps ClientExpediteur profile (still blocked by colis1)
        self.assertEqual(
            self.client.delete(f"/utilisateurs/{u_c1_id}", headers=self.mgr_h).status_code,
            204,
        )
        self.assertEqual(
            self.client.get(f"/clients/{c1_id}", headers=self.mgr_h).status_code,
            200,
        )
        self.assertEqual(
            self.client.delete(f"/clients/{c1_id}", headers=self.mgr_h).status_code,
            409,
        )

    def test_promote_client_to_livreur_keeps_client_access(self) -> None:
        z_id = self.client.post(
            "/zones",
            json={"nom": "Tanger Centre", "code_postal": "90000"},
            headers=self.mgr_h,
        ).json()["id"]
        l_id = self.client.post(
            "/livreurs",
            json={
                "nom": "Idrissi",
                "prenom": "Youssef",
                "telephone": "0666666666",
                "vehicule": "Moto",
                "id_zone": z_id,
            },
            headers=self.mgr_h,
        ).json()["id"]
        u = self.client.post(
            "/utilisateurs",
            json={
                "nom": "Idrissi",
                "prenom": "Youssef",
                "email": "youssef@test.ma",
                "telephone": "0666666666",
                "adresse": "Tanger",
                "mot_de_passe": "password123",
            },
        )
        self.assertEqual(u.status_code, 201)
        u_id = u.json()["id"]
        _, c_h = self._login("youssef@test.ma", "password123")

        # Only manager can promote
        self.assertEqual(
            self.client.post(
                f"/utilisateurs/{u_id}/promouvoir-livreur",
                json={"id_livreur": l_id},
            ).status_code,
            401,
        )
        self.assertEqual(
            self.client.post(
                f"/utilisateurs/{u_id}/promouvoir-livreur",
                json={"id_livreur": l_id},
                headers=c_h,
            ).status_code,
            403,
        )
        # Non-existent livreur -> 404
        self.assertEqual(
            self.client.post(
                f"/utilisateurs/{u_id}/promouvoir-livreur",
                json={"id_livreur": str(uuid.uuid4())},
                headers=self.mgr_h,
            ).status_code,
            404,
        )

        # Promote CLIENT -> LIVREUR keeps user able to act as client too
        promoted = self.client.post(
            f"/utilisateurs/{u_id}/promouvoir-livreur",
            json={"id_livreur": l_id},
            headers=self.mgr_h,
        )
        self.assertEqual(promoted.status_code, 200, promoted.text)
        self.assertEqual(promoted.json()["role"], "LIVREUR")
        self.assertEqual(promoted.json()["id_livreur"], l_id)

        # Re-promoting a LIVREUR -> 409
        self.assertEqual(
            self.client.post(
                f"/utilisateurs/{u_id}/promouvoir-livreur",
                json={"id_livreur": l_id},
                headers=self.mgr_h,
            ).status_code,
            409,
        )

        # Register another client to act as receiver
        u_recv = self.client.post(
            "/utilisateurs",
            json={
                "nom": "Bennani",
                "prenom": "Leila",
                "email": "leila@test.ma",
                "telephone": "0677777777",
                "adresse": "Fes",
                "mot_de_passe": "password123",
            },
        )
        self.assertEqual(u_recv.status_code, 201)
        u_recv_id = u_recv.json()["id"]

        # After re-login, promoted user can access BOTH livreur and client routes (sending creates ClientExpediteur)
        _, l_h = self._login("youssef@test.ma", "password123")
        self.assertEqual(
            self.client.get(f"/livreurs/{l_id}/colis/disponibles", headers=l_h).status_code,
            200,
        )
        sent = self.client.post(
            "/colis",
            json={
                "description": "Colis du livreur",
                "poids": "1.50",
                "priorite": "NORMALE",
                "ville_destination": "Tanger",
                "id_destinataire": u_recv_id,
                "id_zone": z_id,
            },
            headers=l_h,
        )
        self.assertEqual(sent.status_code, 201, sent.text)
        new_c_id = sent.json()["id_client_expediteur"]
        self.assertEqual(
            self.client.get("/colis/mes-colis", headers=l_h).json()["total"],
            1,
        )
        self.assertEqual(
            self.client.get(f"/clients/{new_c_id}/colis", headers=l_h).status_code,
            200,
        )
        self.assertEqual(self.client.get("/zones", headers=l_h).status_code, 200)

    def test_manager_hierarchy_and_many_profiles_per_user(self) -> None:
        z_id = self.client.post(
            "/zones",
            json={"nom": "Agadir", "code_postal": "80000"},
            headers=self.mgr_h,
        ).json()["id"]

        u_client = self.client.post(
            "/utilisateurs",
            json={
                "nom": "Client",
                "prenom": "Multi",
                "email": "multi@test.ma",
                "telephone": "0688888888",
                "adresse": "Agadir Talborjt",
                "mot_de_passe": "password123",
            },
        )
        self.assertEqual(u_client.status_code, 201)
        u_client_id = u_client.json()["id"]

        # Seed a manager with profile fields -> manager can act as client and send parcels
        with self.session_factory() as db:
            mgr_with_profile = Utilisateur(
                nom="Admin",
                prenom="Profile",
                email="mgr2@smartlogi.ma",
                telephone="0600000001",
                adresse="Agadir HQ",
                mot_de_passe_hash=hash_password("manager123"),
                role=RoleUtilisateur.GESTIONNAIRE,
            )
            db.add(mgr_with_profile)
            db.commit()

        _, mgr2_h = self._login("mgr2@smartlogi.ma", "manager123")
        mgr2_id = self.client.get("/auth/me", headers=mgr2_h).json()["id"]

        r1 = self.client.post(
            "/colis",
            json={
                "description": "Colis 1 du manager",
                "poids": "3.00",
                "priorite": "HAUTE",
                "ville_destination": "Agadir",
                "id_destinataire": u_client_id,
                "id_zone": z_id,
            },
            headers=mgr2_h,
        )
        r2 = self.client.post(
            "/colis",
            json={
                "description": "Colis 2 du manager",
                "poids": "2.00",
                "priorite": "NORMALE",
                "ville_destination": "Agadir",
                "id_destinataire": u_client_id,
                "id_zone": z_id,
            },
            headers=mgr2_h,
        )
        self.assertEqual(r1.status_code, 201, r1.text)
        self.assertEqual(r2.status_code, 201, r2.text)
        self.assertNotEqual(r1.json()["id_client_expediteur"], r2.json()["id_client_expediteur"])
        self.assertNotEqual(r1.json()["id_destinataire"], r2.json()["id_destinataire"])
        self.assertEqual(
            self.client.get("/colis/mes-colis?role=sender", headers=mgr2_h).json()["total"],
            2,
        )

        # Receiver user sees both parcels across both Destinataire rows
        _, client_h = self._login("multi@test.ma", "password123")
        self.assertEqual(
            self.client.get("/colis/mes-colis?role=recipient", headers=client_h).json()["total"],
            2,
        )

        # Deleting receiver user keeps both Destinataire rows (with id_utilisateur=NULL)
        self.assertEqual(
            self.client.delete(f"/utilisateurs/{u_client_id}", headers=self.mgr_h).status_code,
            204,
        )
        with self.session_factory() as db:
            d1 = db.get(Destinataire, uuid.UUID(r1.json()["id_destinataire"]))
            d2 = db.get(Destinataire, uuid.UUID(r2.json()["id_destinataire"]))
            self.assertIsNotNone(d1)
            self.assertIsNotNone(d2)
            self.assertIsNone(d1.id_utilisateur)
            self.assertIsNone(d2.id_utilisateur)
        self.assertNotEqual(mgr2_id, u_client_id)

    def test_manager_can_change_any_user_role(self) -> None:
        z_id = self.client.post(
            "/zones",
            json={"nom": "Oujda Centre", "code_postal": "60000"},
            headers=self.mgr_h,
        ).json()["id"]
        l_id = self.client.post(
            "/livreurs",
            json={
                "nom": "Ziani",
                "prenom": "Rachid",
                "telephone": "0651111111",
                "vehicule": "Camion",
                "id_zone": z_id,
            },
            headers=self.mgr_h,
        ).json()["id"]

        u1 = self.client.post(
            "/utilisateurs",
            json={
                "nom": "Ziani",
                "prenom": "Rachid",
                "email": "rachid@test.ma",
                "telephone": "0651111111",
                "adresse": "Oujda",
                "mot_de_passe": "password123",
            },
        )
        self.assertEqual(u1.status_code, 201)
        u1_id = u1.json()["id"]

        u2 = self.client.post(
            "/utilisateurs",
            json={
                "nom": "Mansouri",
                "prenom": "Hajar",
                "email": "hajar@test.ma",
                "telephone": "0652222222",
                "adresse": "Oujda 2",
                "mot_de_passe": "password123",
            },
        )
        self.assertEqual(u2.status_code, 201)
        u2_id = u2.json()["id"]

        _, u1_h = self._login("rachid@test.ma", "password123")
        _, u2_h = self._login("hajar@test.ma", "password123")

        # Only manager can call PATCH /utilisateurs/{id}/role
        self.assertEqual(
            self.client.patch(
                f"/utilisateurs/{u1_id}/role",
                json={"role": "GESTIONNAIRE"},
            ).status_code,
            401,
        )
        self.assertEqual(
            self.client.patch(
                f"/utilisateurs/{u1_id}/role",
                json={"role": "GESTIONNAIRE"},
                headers=u1_h,
            ).status_code,
            403,
        )

        # Non-existent user -> 404
        self.assertEqual(
            self.client.patch(
                f"/utilisateurs/{uuid.uuid4()}/role",
                json={"role": "GESTIONNAIRE"},
                headers=self.mgr_h,
            ).status_code,
            404,
        )

        # Manager cannot demote own role -> 409
        self.assertEqual(
            self.client.patch(
                f"/utilisateurs/{self.mgr_id}/role",
                json={"role": "CLIENT"},
                headers=self.mgr_h,
            ).status_code,
            409,
        )

        # CLIENT -> LIVREUR without id_livreur -> 422
        self.assertEqual(
            self.client.patch(
                f"/utilisateurs/{u1_id}/role",
                json={"role": "LIVREUR"},
                headers=self.mgr_h,
            ).status_code,
            422,
        )
        # CLIENT -> LIVREUR with valid id_livreur -> 200
        to_livreur = self.client.patch(
            f"/utilisateurs/{u1_id}/role",
            json={"role": "LIVREUR", "id_livreur": l_id},
            headers=self.mgr_h,
        )
        self.assertEqual(to_livreur.status_code, 200, to_livreur.text)
        self.assertEqual(to_livreur.json()["role"], "LIVREUR")
        self.assertEqual(to_livreur.json()["id_livreur"], l_id)

        # Another user cannot reuse the same id_livreur -> 409
        self.assertEqual(
            self.client.patch(
                f"/utilisateurs/{u2_id}/role",
                json={"role": "LIVREUR", "id_livreur": l_id},
                headers=self.mgr_h,
            ).status_code,
            409,
        )

        # LIVREUR still cannot call manager-only route -> 403
        self.assertEqual(self.client.get("/utilisateurs", headers=u1_h).status_code, 403)

        # LIVREUR -> GESTIONNAIRE -> 200 (keeps id_livreur and gains manager access immediately)
        to_mgr = self.client.patch(
            f"/utilisateurs/{u1_id}/role",
            json={"role": "GESTIONNAIRE"},
            headers=self.mgr_h,
        )
        self.assertEqual(to_mgr.status_code, 200, to_mgr.text)
        self.assertEqual(to_mgr.json()["role"], "GESTIONNAIRE")
        self.assertEqual(to_mgr.json()["id_livreur"], l_id)
        self.assertEqual(self.client.get("/utilisateurs", headers=u1_h).status_code, 200)

        # Passing id_livreur with CLIENT -> 422
        self.assertEqual(
            self.client.patch(
                f"/utilisateurs/{u1_id}/role",
                json={"role": "CLIENT", "id_livreur": l_id},
                headers=self.mgr_h,
            ).status_code,
            422,
        )

        # Create & assign an undelivered parcel to l_id -> cannot demote u1 to CLIENT -> 409
        colis_id = self.client.post(
            "/colis",
            json={
                "description": "Colis bloqueur",
                "poids": "1.00",
                "priorite": "NORMALE",
                "ville_destination": "Oujda",
                "id_destinataire": u2_id,
                "id_zone": z_id,
            },
            headers=u2_h,
        ).json()["id"]
        self.assertEqual(
            self.client.post(
                f"/colis/{colis_id}/affecter",
                json={"id_livreur": l_id},
                headers=self.mgr_h,
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.patch(
                f"/utilisateurs/{u1_id}/role",
                json={"role": "CLIENT"},
                headers=self.mgr_h,
            ).status_code,
            409,
        )

        # Delete CREE parcel -> now u1 can be changed to CLIENT (clears id_livreur & revokes manager access)
        self.assertEqual(
            self.client.delete(f"/colis/{colis_id}", headers=self.mgr_h).status_code,
            204,
        )
        to_client = self.client.patch(
            f"/utilisateurs/{u1_id}/role",
            json={"role": "CLIENT"},
            headers=self.mgr_h,
        )
        self.assertEqual(to_client.status_code, 200, to_client.text)
        self.assertEqual(to_client.json()["role"], "CLIENT")
        self.assertIsNone(to_client.json()["id_livreur"])
        self.assertEqual(self.client.get("/utilisateurs", headers=u1_h).status_code, 403)


if __name__ == "__main__":
    unittest.main()
