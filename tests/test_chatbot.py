import logging
import os
import unittest
from datetime import datetime
from unittest.mock import patch

os.environ.setdefault("APP_NAME", "SmartLogi SDMS Test")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-unit-tests-only")
os.environ["GROQ_API_KEY"] = ""

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.enums import PrioriteColis, StatutColis
from app.core.exceptions import ServiceUnavailableException
from app.main import app
from app.modules.chatbot.client_ia import ClientIA, GroqClientIA
from app.modules.chatbot.dependencies import get_client_ia
from app.modules.chatbot.service import construire_contexte, lire_prompt_systeme
from app.modules.clients.models import ClientExpediteur
from app.modules.colis.models import Colis
from app.modules.colis.schemas import EtapeSuiviResponse, SuiviColisResponse
from app.modules.destinataires.models import Destinataire
from app.modules.historiques.models import HistoriqueLivraison
from app.modules.livreurs.models import Livreur
from app.modules.zones.models import Zone


class FakeClientIA(ClientIA):
    def __init__(self, reply: str = "Réponse simulée") -> None:
        self.reply = reply
        self.calls: list[list[dict[str, str]]] = []

    def envoyer(self, messages: list[dict[str, str]]) -> str:
        self.calls.append(messages)
        return self.reply


class LogCapture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(self.format(record))


class TestChatbot(unittest.TestCase):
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
        self.numero = self._seed_parcel()

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        self.engine.dispose()

    def _seed_parcel(self) -> str:
        with self.session_factory() as db:
            zone = Zone(nom="Casablanca Anfa", code_postal="20000")
            client_exp = ClientExpediteur(
                nom="SECRET_SENDER_LAST",
                prenom="SECRET_SENDER_NAME",
                email="secret-sender@test.ma",
                telephone="0699999991",
                adresse="SECRET_SENDER_ADDRESS",
            )
            recipient = Destinataire(
                nom="SECRET_RECIPIENT_LAST",
                prenom="SECRET_RECIPIENT_NAME",
                email="secret-recipient@test.ma",
                telephone="0699999992",
                adresse="SECRET_RECIPIENT_ADDRESS",
            )
            livreur = Livreur(
                nom="SECRET_DRIVER_LAST",
                prenom="SECRET_DRIVER_NAME",
                telephone="0699999993",
                vehicule="Moto",
                zone=zone,
            )
            colis = Colis(
                numero_suivi="SL-2026-000123",
                description="SECRET_DESCRIPTION",
                poids=2.50,
                statut=StatutColis.EN_STOCK.value,
                priorite=PrioriteColis.HAUTE.value,
                ville_destination="Marrakech",
                date_creation=datetime(2026, 12, 20, 10, 0, 0),
                client_expediteur=client_exp,
                destinataire=recipient,
                zone=zone,
                livreur=livreur,
            )
            db.add_all([
                zone,
                client_exp,
                recipient,
                livreur,
                colis,
                HistoriqueLivraison(
                    statut=StatutColis.CREE.value,
                    date_changement=datetime(2026, 12, 20, 10, 0, 0),
                    commentaire="SECRET_HISTORY_COMMENT_1",
                    colis=colis,
                ),
                HistoriqueLivraison(
                    statut=StatutColis.EN_STOCK.value,
                    date_changement=datetime(2026, 12, 21, 14, 30, 0),
                    commentaire="SECRET_HISTORY_COMMENT_2",
                    colis=colis,
                ),
            ])
            db.commit()
            return colis.numero_suivi

    def test_lire_prompt_systeme(self) -> None:
        prompt = lire_prompt_systeme()
        self.assertIn("SmartLogi", prompt)
        self.assertIn("EN_STOCK", prompt)

    def test_construire_contexte(self) -> None:
        suivi = SuiviColisResponse(
            numero_suivi="SL-2026-000123",
            statut=StatutColis.EN_STOCK,
            priorite=PrioriteColis.HAUTE,
            ville_destination="Marrakech",
            date_creation=datetime(2026, 12, 20, 10, 0, 0),
            etapes=[
                EtapeSuiviResponse(
                    statut="CREE",
                    date_changement=datetime(2026, 12, 20, 10, 0, 0),
                ),
                EtapeSuiviResponse(
                    statut="EN_STOCK",
                    date_changement=datetime(2026, 12, 21, 14, 30, 0),
                ),
            ],
        )
        ctx = construire_contexte(suivi)
        for expected in ("SL-2026-000123", "EN_STOCK", "HAUTE", "Marrakech", "CREE"):
            self.assertIn(expected, ctx)

    def test_public_suivi_and_missing_key_503(self) -> None:
        r = self.client.get(f"/suivi/{self.numero}")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("SECRET_", r.text)
        self.assertEqual(
            [e["statut"] for e in r.json()["etapes"]],
            ["CREE", "EN_STOCK"],
        )
        self.assertEqual(self.client.get("/suivi/SL-UNKNOWN").status_code, 404)

        r = self.client.post(
            "/chatbot/messages",
            json={"question": "Que veut dire EN_STOCK ?"},
        )
        self.assertEqual(r.status_code, 503)
        self.assertEqual(self.client.get(f"/suivi/{self.numero}").status_code, 200)

    def test_chatbot_messages_with_fake_client(self) -> None:
        fake = FakeClientIA("Votre colis est EN_STOCK.")
        app.dependency_overrides[get_client_ia] = lambda: fake

        r = self.client.post(
            "/chatbot/messages",
            json={"question": "Que veut dire EN_STOCK ?"},
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual([m["role"] for m in fake.calls[-1]], ["system", "user"])

        r = self.client.post(
            "/chatbot/messages",
            json={"question": "Où est mon colis ?", "numero_suivi": self.numero},
        )
        self.assertEqual(r.status_code, 200)
        msgs = fake.calls[-1]
        self.assertEqual([m["role"] for m in msgs], ["system", "system", "user"])
        sent = "\n".join(m["content"] for m in msgs)
        for forbidden in (
            "SECRET_SENDER",
            "SECRET_RECIPIENT",
            "SECRET_DRIVER",
            "SECRET_HISTORY_COMMENT",
            "SECRET_DESCRIPTION",
            "secret-sender@test.ma",
            "0699999991",
        ):
            self.assertNotIn(forbidden, sent)

        before = len(fake.calls)
        self.assertEqual(
            self.client.post(
                "/chatbot/messages",
                json={"question": "Où est mon colis ?", "numero_suivi": "SL-INCONNU"},
            ).status_code,
            404,
        )
        for bad_q in ("", "   ", "a", "x" * 501):
            self.assertEqual(
                self.client.post("/chatbot/messages", json={"question": bad_q}).status_code,
                422,
            )
        self.assertEqual(len(fake.calls), before)

    def test_groq_client_failure_modes_and_no_key_leak(self) -> None:
        fake_secret = "gsk_super_secret_should_never_be_logged"
        handler = LogCapture()
        ia_logger = logging.getLogger("app.modules.chatbot.client_ia")
        ia_logger.addHandler(handler)
        req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")

        try:
            with self.assertRaises(ServiceUnavailableException):
                GroqClientIA("", "openai/gpt-oss-20b", 5).envoyer(
                    [{"role": "user", "content": "hi"}]
                )

            groq = GroqClientIA(fake_secret, "openai/gpt-oss-20b", 5)

            for side_effect, ret_val in (
                (httpx.TimeoutException("timeout"), None),
                (None, httpx.Response(401, request=req)),
                (None, httpx.Response(429, request=req)),
                (httpx.ConnectError("down", request=req), None),
                (None, httpx.Response(200, request=req, json={"bad": True})),
                (
                    None,
                    httpx.Response(
                        200,
                        request=req,
                        json={"choices": [{"message": {"content": "   "}}]},
                    ),
                ),
            ):
                with patch(
                    "httpx.post",
                    side_effect=side_effect,
                    return_value=ret_val,
                ):
                    with self.assertRaises(ServiceUnavailableException):
                        groq.envoyer([{"role": "user", "content": "hi"}])

            with patch(
                "httpx.post",
                return_value=httpx.Response(
                    200,
                    request=req,
                    json={"choices": [{"message": {"content": "  OK  "}}]},
                ),
            ):
                self.assertEqual(groq.envoyer([{"role": "user", "content": "hi"}]), "OK")

            logs = "\n".join(handler.messages)
            self.assertNotIn(fake_secret, logs)
            self.assertIn("401", logs)
            self.assertIn("429", logs)
        finally:
            ia_logger.removeHandler(handler)


if __name__ == "__main__":
    unittest.main()
