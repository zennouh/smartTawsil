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
        u2 = self.client.post(
            "/utilisateurs",
            json={
                "email": "admin2@smartlogi.ma",
                "mot_de_passe": "password123",
                "role": "GESTIONNAIRE",
            },
            headers=self.mgr_h,
        )
        self.assertEqual(u2.status_code, 201)
        u2_id = u2.json()["id"]
        _, u2_h = self._login("admin2@smartlogi.ma", "password123")
        self.assertEqual(self.client.get("/auth/me", headers=u2_h).status_code, 200)
        self.assertEqual(
            self.client.delete(f"/utilisateurs/{u2_id}", headers=self.mgr_h).status_code,
            204,
        )
        self.assertEqual(self.client.get("/auth/me", headers=u2_h).status_code, 401)

        # Invalid role link validation -> 422
        self.assertEqual(
            self.client.post(
                "/utilisateurs",
                json={
                    "email": "bad@smartlogi.ma",
                    "mot_de_passe": "password123",
                    "role": "GESTIONNAIRE",
                    "id_livreur": str(uuid.uuid4()),
                },
                headers=self.mgr_h,
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.post(
                "/utilisateurs",
                json={
                    "email": "bad2@smartlogi.ma",
                    "mot_de_passe": "password123",
                    "role": "LIVREUR",
                },
                headers=self.mgr_h,
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.post(
                "/utilisateurs",
                json={
                    "email": "bad3@smartlogi.ma",
                    "mot_de_passe": "password123",
                    "role": "CLIENT",
                    "id_livreur": str(uuid.uuid4()),
                },
                headers=self.mgr_h,
            ).status_code,
            422,
        )
        # > 72 bytes UTF-8 password -> 422
        self.assertEqual(
            self.client.post(
                "/utilisateurs",
                json={
                    "email": "longpw@smartlogi.ma",
                    "mot_de_passe": "é" * 40,
                    "role": "GESTIONNAIRE",
                },
                headers=self.mgr_h,
            ).status_code,
            422,
        )
        # Duplicate email (case-insensitive) -> 409
        self.assertEqual(
            self.client.post(
                "/utilisateurs",
                json={
                    "email": "ADMIN@SMARTLOGI.MA",
                    "mot_de_passe": "password123",
                    "role": "GESTIONNAIRE",
                },
                headers=self.mgr_h,
            ).status_code,
            409,
        )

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

        # 2. Manager creates clients and livreurs
        c1_id = self.client.post(
            "/clients",
            json={
                "nom": "Alaoui",
                "prenom": "Sara",
                "email": "sara@test.ma",
                "telephone": "0611111111",
                "adresse": "Casa Rue 1",
            },
            headers=self.mgr_h,
        ).json()["id"]
        c2_id = self.client.post(
            "/clients",
            json={
                "nom": "Fassi",
                "prenom": "Nadia",
                "email": "nadia@test.ma",
                "telephone": "0622222222",
                "adresse": "Rabat Rue 2",
            },
            headers=self.mgr_h,
        ).json()["id"]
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

        # 3. Manager creates accounts linked to profiles (non-existent profile -> 404)
        self.assertEqual(
            self.client.post(
                "/utilisateurs",
                json={
                    "email": "ghost@test.ma",
                    "mot_de_passe": "password123",
                    "role": "LIVREUR",
                    "id_livreur": str(uuid.uuid4()),
                },
                headers=self.mgr_h,
            ).status_code,
            404,
        )

        u_c1 = self.client.post(
            "/utilisateurs",
            json={
                "email": "sara@test.ma",
                "mot_de_passe": "password123",
                "role": "CLIENT",
                "id_client_expediteur": c1_id,
            },
            headers=self.mgr_h,
        )
        self.assertEqual(u_c1.status_code, 201)
        u_c1_id = u_c1.json()["id"]

        # Cannot create a second account for the same client -> 409
        self.assertEqual(
            self.client.post(
                "/utilisateurs",
                json={
                    "email": "sara2@test.ma",
                    "mot_de_passe": "password123",
                    "role": "CLIENT",
                    "id_client_expediteur": c1_id,
                },
                headers=self.mgr_h,
            ).status_code,
            409,
        )

        u_c2_id = self.client.post(
            "/utilisateurs",
            json={
                "email": "nadia@test.ma",
                "mot_de_passe": "password123",
                "role": "CLIENT",
                "id_client_expediteur": c2_id,
            },
            headers=self.mgr_h,
        ).json()["id"]
        u_l1_id = self.client.post(
            "/utilisateurs",
            json={
                "email": "karim@test.ma",
                "mot_de_passe": "password123",
                "role": "LIVREUR",
                "id_livreur": l1_id,
            },
            headers=self.mgr_h,
        ).json()["id"]
        self.client.post(
            "/utilisateurs",
            json={
                "email": "omar@test.ma",
                "mot_de_passe": "password123",
                "role": "LIVREUR",
                "id_livreur": l2_id,
            },
            headers=self.mgr_h,
        )

        # Cannot delete client/livreur linked to an account -> 409
        self.assertEqual(
            self.client.delete(f"/clients/{c1_id}", headers=self.mgr_h).status_code, 409
        )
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

        # 4. RBAC & own-profile checks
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
        self.assertEqual(self.client.get("/zones", headers=l1_h).status_code, 403)
        self.assertEqual(self.client.get("/clients", headers=l1_h).status_code, 403)
        self.assertEqual(
            self.client.get(f"/livreurs/{l2_id}/colis", headers=l1_h).status_code, 403
        )
        self.assertEqual(
            self.client.get(f"/clients/{c2_id}/colis", headers=c1_h).status_code, 403
        )
        self.assertEqual(self.client.get("/destinataires", headers=c1_h).status_code, 403)

        # Client creates an external recipient via POST /destinataires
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

        # Find Nadia's auto-created Destinataire profile
        all_dest = self.client.get("/destinataires", headers=self.mgr_h).json()["data"]
        nadia_dest_id = next(d["id"] for d in all_dest if d["id_utilisateur"] == u_c2_id)
        sara_dest_id = next(d["id"] for d in all_dest if d["id_utilisateur"] == u_c1_id)

        # 5. Sara sends colis1 to Nadia; Nadia sends colis2 to Sara
        r1 = self.client.post(
            f"/clients/{c1_id}/colis",
            json={
                "description": "PC Portable",
                "poids": "5.00",
                "priorite": "HAUTE",
                "ville_destination": "Casablanca",
                "id_destinataire": nadia_dest_id,
                "id_zone": z1_id,
            },
            headers=c1_h,
        )
        self.assertEqual(r1.status_code, 201)
        colis_id = r1.json()["id"]
        numero = r1.json()["numero_suivi"]
        self.assertTrue(numero.endswith("-000001"))

        r2 = self.client.post(
            f"/clients/{c2_id}/colis",
            json={
                "description": "Livre",
                "poids": "1.20",
                "priorite": "BASSE",
                "ville_destination": "Rabat",
                "id_destinataire": sara_dest_id,
                "id_zone": z2_id,
            },
            headers=c2_h,
        )
        self.assertEqual(r2.status_code, 201)
        colis2_id = r2.json()["id"]

        # role=all / sender / recipient filter on /clients/{id}/colis
        self.assertEqual(
            self.client.get(f"/clients/{c1_id}/colis?role=all", headers=c1_h).json()["total"],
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
            self.client.get("/clients?query=alaoui", headers=self.mgr_h).json()["total"], 1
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


if __name__ == "__main__":
    unittest.main()
