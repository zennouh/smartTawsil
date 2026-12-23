import logging
import os
import unittest
from datetime import datetime
from unittest.mock import patch

os.environ.setdefault("APP_NAME", "smarttawsil-test")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-unit-tests-only")
os.environ["GROQ_API_KEY"] = ""

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core import PrioriteEnum, ServiceUnavailableException, StatutEnum
from app.core.database import Base, get_db
from app.main import app
from app.modules.chatbot.client_ia import ClientIA, GroqClientIA
from app.modules.chatbot.dependencies import get_client_ia
from app.modules.chatbot.services import construire_contexte, lire_prompt_systeme
from app.modules.client.model import ClientExp
from app.modules.colis.model import Colis
from app.modules.colis.schemas import EtapeSuiviResponse, SuiviColisResponse
from app.modules.delivery.model import Livreur
from app.modules.historiquelivraison.model import HistoriqueLivraison
from app.modules.recipient.model import Destinataire
from app.modules.zone.model import Zone


class FakeClientIA(ClientIA):
    def __init__(self, reply: str = "Reponse simulee") -> None:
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
            zone = Zone(name="Casablanca Anfa", code_postal=20000)
            client_exp = ClientExp(
                name="SECRET_SENDER_NAME",
                last_name="SECRET_SENDER_LAST",
                email="secret-sender@test.ma",
                telephone="0699999991",
                adress="SECRET_SENDER_ADDRESS",
            )
            recipient = Destinataire(
                name="SECRET_RECIPIENT_NAME",
                last_name="SECRET_RECIPIENT_LAST",
                email="secret-recipient@test.ma",
                telephone="0699999992",
                adress="SECRET_RECIPIENT_ADDRESS",
            )
            livreur = Livreur(
                name="SECRET_DRIVER_NAME",
                last_name="SECRET_DRIVER_LAST",
                telephone="0699999993",
                vehicule="Moto",
                zone=zone,
            )
            colis = Colis(
                numero_suivi="SL-2026-000123",
                description="SECRET_DESCRIPTION",
                poids=2.50,
                statut=StatutEnum.EN_STOCK.value,
                priorite=PrioriteEnum.HAUTE.value,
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
                    statut=StatutEnum.CREE.value,
                    date_changement=datetime(2026, 12, 20, 10, 0, 0),
                    commentaire="SECRET_HISTORY_COMMENT_1",
                    colis=colis,
                ),
                HistoriqueLivraison(
                    statut=StatutEnum.EN_STOCK.value,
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
            statut=StatutEnum.EN_STOCK,
            priorite=PrioriteEnum.HAUTE,
            ville_destination="Marrakech",
            date_creation=datetime(2026, 12, 20, 10, 0, 0),
            historique=[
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

    def test_construire_contexte_empty_history(self) -> None:
        suivi = SuiviColisResponse(
            numero_suivi="SL-2026-000999",
            statut=StatutEnum.CREE,
            priorite=PrioriteEnum.NORMALE,
            ville_destination="Fes",
            date_creation=datetime(2026, 12, 20, 10, 0, 0),
            historique=[],
        )
        ctx = construire_contexte(suivi)
        self.assertIn("aucune etape enregistree", ctx)

    def test_public_suivi_and_missing_key_503(self) -> None:
        r = self.client.get(f"/suivi/{self.numero}")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("SECRET_", r.text)
        self.assertNotIn("secret-", r.text)
        self.assertEqual(
            [e["statut"] for e in r.json()["historique"]],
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

        # General question -> system + user
        r = self.client.post(
            "/chatbot/messages",
            json={"question": "Que veut dire EN_STOCK ?"},
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["reponse"], "Votre colis est EN_STOCK.")
        self.assertEqual([m["role"] for m in fake.calls[-1]], ["system", "user"])

        # Valid tracking number -> system + context + user, zero PII
        r = self.client.post(
            "/chatbot/messages",
            json={"question": "Ou est mon colis ?", "numero_suivi": self.numero},
        )
        self.assertEqual(r.status_code, 200)
        msgs = fake.calls[-1]
        self.assertEqual([m["role"] for m in msgs], ["system", "system", "user"])
        sent = "\n".join(m["content"] for m in msgs)
        self.assertIn("SL-2026-000123", sent)
        self.assertIn("EN_STOCK", sent)
        for forbidden in (
            "SECRET_SENDER",
            "SECRET_RECIPIENT",
            "SECRET_DRIVER",
            "SECRET_HISTORY_COMMENT",
            "SECRET_DESCRIPTION",
            "secret-sender@test.ma",
            "secret-recipient@test.ma",
            "0699999991",
            "0699999992",
            "0699999993",
        ):
            self.assertNotIn(forbidden, sent)

        # Unknown tracking number -> 404 without calling LLM
        before = len(fake.calls)
        r = self.client.post(
            "/chatbot/messages",
            json={"question": "Ou est mon colis ?", "numero_suivi": "SL-INCONNU"},
        )
        self.assertEqual(r.status_code, 404)
        self.assertEqual(len(fake.calls), before)

        # Invalid questions -> 422 without calling LLM
        for bad_q in ("", "   ", "a", "x" * 501):
            r = self.client.post("/chatbot/messages", json={"question": bad_q})
            self.assertEqual(r.status_code, 422)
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

            with patch("httpx.post", side_effect=httpx.TimeoutException("timeout")):
                with self.assertRaises(ServiceUnavailableException):
                    groq.envoyer([{"role": "user", "content": "hi"}])

            with patch("httpx.post", return_value=httpx.Response(401, request=req)):
                with self.assertRaises(ServiceUnavailableException):
                    groq.envoyer([{"role": "user", "content": "hi"}])

            with patch("httpx.post", return_value=httpx.Response(429, request=req)):
                with self.assertRaises(ServiceUnavailableException):
                    groq.envoyer([{"role": "user", "content": "hi"}])

            with patch(
                "httpx.post",
                side_effect=httpx.ConnectError("down", request=req),
            ):
                with self.assertRaises(ServiceUnavailableException):
                    groq.envoyer([{"role": "user", "content": "hi"}])

            with patch(
                "httpx.post",
                return_value=httpx.Response(200, request=req, json={"bad": True}),
            ):
                with self.assertRaises(ServiceUnavailableException):
                    groq.envoyer([{"role": "user", "content": "hi"}])

            with patch(
                "httpx.post",
                return_value=httpx.Response(
                    200,
                    request=req,
                    json={"choices": [{"message": {"content": "   "}}]},
                ),
            ):
                with self.assertRaises(ServiceUnavailableException):
                    groq.envoyer([{"role": "user", "content": "hi"}])

            with patch(
                "httpx.post",
                return_value=httpx.Response(
                    200,
                    request=req,
                    json={"choices": [{"message": {"content": "  Reponse OK  "}}]},
                ),
            ):
                self.assertEqual(
                    groq.envoyer([{"role": "user", "content": "hi"}]),
                    "Reponse OK",
                )

            logs = "\n".join(handler.messages)
            self.assertNotIn(fake_secret, logs)
            self.assertIn("401", logs)
            self.assertIn("429", logs)
        finally:
            ia_logger.removeHandler(handler)


if __name__ == "__main__":
    unittest.main()
