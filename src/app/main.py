# activate venv: source .venv/Scripts/activate
# run app: uvicorn app.main:app --reload
# mirror edit: alembic revision --autogenerate -m "message"
# apply migration: alembic upgrade head
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.core import (SmartTawsilException,
                      logging_setup, smart_tawsil_exception_handler, general_exception_handler)
from app.core.jwt_middleware import JWTMiddleware
# Register all ORM models before routes can trigger mapper configuration.
from app.modules.client import ClientExp, client_expediteur_router
from app.modules.colis import Colis, colis_router
from app.modules.recipient import Destinataire, destinataire_router
from app.modules.historiquelivraison import (
    HistoriqueLivraison,
    historique_livraison_router,
)
from app.modules.delivery import Livreur
from app.modules.zone import zone_router
from app.modules.delivery import livreur_router
from app.modules.user import User, auth_router
import logging

# from app.modules.livreur.model import Livreur
# from app.modules.livreur.routes import livreur_router

logging_setup()

logger = logging.getLogger(__name__)

app = FastAPI()
app.add_middleware(JWTMiddleware)

app.include_router(zone_router)
app.include_router(livreur_router)
app.include_router(client_expediteur_router)
app.include_router(colis_router)
app.include_router(destinataire_router)
app.include_router(historique_livraison_router)
app.include_router(auth_router)

logger.info("Smart Tawsile application started")



app.add_exception_handler(SmartTawsilException, smart_tawsil_exception_handler)

app.add_exception_handler(Exception, general_exception_handler)
