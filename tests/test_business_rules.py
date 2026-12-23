import os
import pathlib
import shutil
import unittest
import uuid

os.environ.setdefault("APP_NAME", "smarttawsil-test")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-unit-tests-only")
os.environ["GROQ_API_KEY"] = ""

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.enum import UserRole
from app.core.security import hash_password
from app.main import app
from app.modules.historiquelivraison.model import HistoriqueLivraison
from app.modules.user.model import User


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


class TestBusinessRules(unittest.TestCase):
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
            db.add(
                User(
                    email="mgr@smartlogi.ma",
                    password_hash=hash_password("manager123"),
                    role=UserRole.MANAGER,
                )
            )
            db.commit()

        self.mgr_h = _headers(
            self.client.post(
                "/auth/login",
                data={"username": "mgr@smartlogi.ma", "password": "manager123"},
            ).json()["access_token"]
        )

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        self.engine.dispose()
        shutil.rmtree("uploads", ignore_errors=True)

    def _signup(self, payload: dict) -> tuple[dict[str, str], str]:
        token = self.client.post("/auth/signup", json=payload).json()["access_token"]
        h = _headers(token)
        me_path = {
            "client": "/clients/me",
            "recipient": "/destinataires/me",
            "delivery": "/livreurs/me",
        }[payload["type"]]
        return h, self.client.get(me_path, headers=h).json()["id"]

    def test_full_sdms_workflow(self) -> None:
        # Zones + unique code_postal
        z1 = self.client.post(
            "/zones",
            json={"name": "Casablanca Centre", "code_postal": 20000},
            headers=self.mgr_h,
        )
        self.assertEqual(z1.status_code, 201)
        z1_id = z1.json()["id"]
        self.assertEqual(
            self.client.post(
                "/zones",
                json={"name": "Casablanca Autre", "code_postal": 20000},
                headers=self.mgr_h,
            ).status_code,
            409,
        )
        z2_id = self.client.post(
            "/zones",
            json={"name": "Rabat Agdal", "code_postal": 10090},
            headers=self.mgr_h,
        ).json()["id"]

        # Signup accounts
        c1_h, c1_id = self._signup({
            "type": "client",
            "email": "sara@test.ma",
            "password": "password123",
            "name": "Sara",
            "last_name": "Alaoui",
            "telephone": "0611111111",
            "adress": "Casa Rue 1",
        })
        _, r1_id = self._signup({
            "type": "recipient",
            "email": "nadia@test.ma",
            "password": "password123",
            "name": "Nadia",
            "last_name": "Fassi",
            "telephone": "0622222222",
            "adress": "Rabat Rue 2",
        })
        l1_h, l1_id = self._signup({
            "type": "delivery",
            "email": "karim@test.ma",
            "password": "password123",
            "name": "Karim",
            "last_name": "Berrada",
            "telephone": "0633333333",
            "vehicule": "Moto",
            "zone_id": z1_id,
        })
        l2_h, l2_id = self._signup({
            "type": "delivery",
            "email": "omar@test.ma",
            "password": "password123",
            "name": "Omar",
            "last_name": "Tazi",
            "telephone": "0644444444",
            "vehicule": "Van",
            "zone_id": z2_id,
        })

        # Paginated livreurs + search
        liv_page = self.client.get("/livreurs?page=1&page_size=1", headers=self.mgr_h)
        self.assertEqual(liv_page.status_code, 200)
        self.assertEqual(liv_page.json()["total"], 2)
        self.assertEqual(liv_page.json()["pages"], 2)
        self.assertEqual(
            self.client.get("/livreurs?query=moto", headers=self.mgr_h).json()["total"],
            1,
        )
        self.assertEqual(
            self.client.get("/clients?query=alaoui", headers=self.mgr_h).json()["total"],
            1,
        )

        # Cannot delete zone with livreurs
        self.assertEqual(
            self.client.delete(f"/zones/{z1_id}", headers=self.mgr_h).status_code,
            409,
        )

        # Decimal poids validation & ownership check
        self.assertEqual(
            self.client.post(
                "/colis",
                json={
                    "description": "PC Portable",
                    "poids": "2.345",
                    "ville_destination": "Casablanca",
                    "id_destinataire": r1_id,
                    "id_zone": z1_id,
                },
                headers=c1_h,
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.post(
                "/colis",
                json={
                    "description": "PC Portable",
                    "poids": "2.50",
                    "ville_destination": "Casablanca",
                    "id_client_expediteur": str(uuid.uuid4()),
                    "id_destinataire": r1_id,
                    "id_zone": z1_id,
                },
                headers=c1_h,
            ).status_code,
            403,
        )

        # Valid parcel creations
        r1 = self.client.post(
            "/colis",
            json={
                "description": "PC Portable",
                "poids": "5.00",
                "priorite": "HAUTE",
                "ville_destination": "Casablanca",
                "id_destinataire": r1_id,
                "id_zone": z1_id,
            },
            headers=c1_h,
        )
        self.assertEqual(r1.status_code, 201)
        colis_id = r1.json()["id"]
        self.assertTrue(r1.json()["numero_suivi"].endswith("-000001"))
        self.assertEqual(r1.json()["statut"], "CREE")
        self.assertIsNone(r1.json()["id_livreur"])

        r2 = self.client.post(
            "/colis",
            json={
                "description": "Livres",
                "poids": "1.20",
                "priorite": "BASSE",
                "ville_destination": "Rabat",
                "id_client_expediteur": c1_id,
                "id_destinataire": r1_id,
                "id_zone": z2_id,
            },
            headers=self.mgr_h,
        )
        self.assertEqual(r2.status_code, 201)
        colis2_id = r2.json()["id"]
        self.assertTrue(r2.json()["numero_suivi"].endswith("-000002"))

        # Sorting by poids works
        sorted_asc = self.client.get(
            "/colis?sort_by=poids&order=asc", headers=self.mgr_h
        ).json()["data"]
        self.assertEqual([c["poids"] for c in sorted_asc], ["1.20", "5.00"])
        sorted_desc = self.client.get(
            f"/clients/{c1_id}/colis?sort_by=poids&order=desc", headers=c1_h
        ).json()["data"]
        self.assertEqual([c["poids"] for c in sorted_desc], ["5.00", "1.20"])

        # History read-only
        hist = self.client.get(f"/colis/{colis_id}/historique", headers=self.mgr_h).json()
        self.assertEqual(len(hist), 1)
        self.assertEqual(
            self.client.post("/historiques-livraisons", json={}, headers=self.mgr_h).status_code,
            405,
        )
        self.assertEqual(
            self.client.patch(
                f"/historiques-livraisons/{hist[0]['id']}", json={}, headers=self.mgr_h
            ).status_code,
            405,
        )
        self.assertEqual(
            self.client.delete(
                f"/historiques-livraisons/{hist[0]['id']}", headers=self.mgr_h
            ).status_code,
            405,
        )

        # Cannot delete client/recipient linked to parcels
        self.assertEqual(
            self.client.delete(f"/clients/{c1_id}", headers=self.mgr_h).status_code, 409
        )
        self.assertEqual(
            self.client.delete(f"/destinataires/{r1_id}", headers=self.mgr_h).status_code,
            409,
        )

        # Assignment rules + zone change cancels assignment + logs history
        self.assertEqual(
            self.client.post(
                f"/colis/{colis_id}/statut", json={"statut": "COLLECTE"}, headers=l1_h
            ).status_code,
            409,
        )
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
        r = self.client.patch(
            f"/colis/{colis_id}", json={"id_zone": z2_id}, headers=self.mgr_h
        )
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.json()["id_livreur"])
        hist = self.client.get(f"/colis/{colis_id}/historique", headers=self.mgr_h).json()
        self.assertIn("Annulation", hist[-1]["commentaire"])

        # Reassign back to z1 / l1
        self.client.patch(f"/colis/{colis_id}", json={"id_zone": z1_id}, headers=self.mgr_h)
        self.client.post(
            f"/colis/{colis_id}/affecter",
            json={"id_livreur": l1_id},
            headers=self.mgr_h,
        )

        # Cannot delete livreur or change zone while holding undelivered parcel
        self.assertEqual(
            self.client.delete(f"/livreurs/{l1_id}", headers=self.mgr_h).status_code, 409
        )
        self.assertEqual(
            self.client.patch(
                f"/livreurs/{l1_id}", json={"zone_id": z2_id}, headers=self.mgr_h
            ).status_code,
            409,
        )

        # Forbidden update fields
        for bad in (
            {"statut": "LIVRE"},
            {"numero_suivi": "SL-FAKE"},
            {"id_client_expediteur": c1_id},
            {"id_livreur": l2_id},
        ):
            self.assertEqual(
                self.client.patch(
                    f"/colis/{colis_id}", json=bad, headers=self.mgr_h
                ).status_code,
                422,
            )

        # Lifecycle & proof upload
        self.assertEqual(
            self.client.post(
                f"/colis/{colis_id}/statut", json={"statut": "COLLECTE"}, headers=l2_h
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                f"/colis/{colis_id}/statut", json={"statut": "EN_STOCK"}, headers=l1_h
            ).status_code,
            409,
        )
        self.assertEqual(
            self.client.post(
                f"/colis/{colis_id}/statut",
                json={"statut": "COLLECTE", "commentaire": "Pris en charge"},
                headers=l1_h,
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.patch(
                f"/colis/{colis_id}", json={"description": "Changed"}, headers=self.mgr_h
            ).status_code,
            409,
        )
        self.assertEqual(
            self.client.patch(
                f"/colis/{colis_id}", json={"priorite": "NORMALE"}, headers=self.mgr_h
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.delete(f"/colis/{colis_id}", headers=self.mgr_h).status_code, 409
        )
        self.assertEqual(
            self.client.post(
                f"/colis/{colis_id}/preuve",
                files={"file": ("proof.pdf", b"%PDF-1.4 fake", "application/pdf")},
                headers=l1_h,
            ).status_code,
            409,
        )
        self.client.post(f"/colis/{colis_id}/statut", json={"statut": "EN_STOCK"}, headers=l1_h)
        self.client.post(f"/colis/{colis_id}/statut", json={"statut": "EN_TRANSIT"}, headers=l1_h)

        # Cannot mark LIVRE without proof
        self.assertEqual(
            self.client.post(
                f"/colis/{colis_id}/statut", json={"statut": "LIVRE"}, headers=l1_h
            ).status_code,
            422,
        )
        # Invalid proof file rejected
        self.assertEqual(
            self.client.post(
                f"/colis/{colis_id}/preuve",
                files={"file": ("fake.png", b"not png", "image/png")},
                headers=l1_h,
            ).status_code,
            422,
        )
        # Valid upload + replacement removes old file
        up1 = self.client.post(
            f"/colis/{colis_id}/preuve",
            files={"file": ("p1.png", b"\x89PNG\r\n\x1a\nimg", "image/png")},
            headers=l1_h,
        )
        p1 = pathlib.Path(up1.json()["chemin_preuve_livraison"])
        self.assertTrue(p1.exists())
        up2 = self.client.post(
            f"/colis/{colis_id}/preuve",
            files={"file": ("p2.pdf", b"%PDF-1.4doc", "application/pdf")},
            headers=l1_h,
        )
        p2 = pathlib.Path(up2.json()["chemin_preuve_livraison"])
        self.assertTrue(p2.exists())
        self.assertFalse(p1.exists())

        # Deliver & verify immutability + driver zone now editable
        self.assertEqual(
            self.client.post(
                f"/colis/{colis_id}/statut", json={"statut": "LIVRE"}, headers=l1_h
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.patch(
                f"/colis/{colis_id}", json={"priorite": "HAUTE"}, headers=self.mgr_h
            ).status_code,
            409,
        )
        self.assertEqual(
            self.client.patch(
                f"/livreurs/{l1_id}", json={"zone_id": z2_id}, headers=self.mgr_h
            ).status_code,
            200,
        )

        # Livreur colis filter + sort_by
        liv_colis = self.client.get(
            f"/livreurs/{l1_id}/colis?zone_id={z1_id}&sort_by=statut&order=asc",
            headers=l1_h,
        )
        self.assertEqual(liv_colis.status_code, 200)
        self.assertEqual(liv_colis.json()["total"], 1)

        # Deleting CREE parcel removes its history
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


if __name__ == "__main__":
    unittest.main()
