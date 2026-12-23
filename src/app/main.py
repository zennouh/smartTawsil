import logging

from fastapi import FastAPI

from app.core import (
    SmartTawsilException,
    general_exception_handler,
    logging_setup,
    smart_tawsil_exception_handler,
)
# Import module models before routing so SQLAlchemy configures all mappers.
from app.modules.chatbot.routes import chatbot_router
from app.modules.client.model import ClientExp
from app.modules.client.routes import client_expediteur_router
from app.modules.colis.model import Colis
from app.modules.colis.routes import colis_router, suivi_router
from app.modules.delivery.model import Livreur
from app.modules.delivery.routes import livreur_router
from app.modules.historiquelivraison.model import HistoriqueLivraison
from app.modules.historiquelivraison.routes import historique_livraison_router
from app.modules.recipient.model import Destinataire
from app.modules.recipient.routes import destinataire_router
from app.modules.user.model import User
from app.modules.user.routes import auth_router
from app.modules.zone.model import Zone
from app.modules.zone.routes import zone_router

logging_setup()
logger = logging.getLogger(__name__)

app = FastAPI(title="SmartTawsil API")

app.include_router(auth_router)
app.include_router(suivi_router)
app.include_router(chatbot_router)
app.include_router(zone_router)
app.include_router(livreur_router)
app.include_router(client_expediteur_router)
app.include_router(destinataire_router)
app.include_router(colis_router)
app.include_router(historique_livraison_router)

app.add_exception_handler(SmartTawsilException, smart_tawsil_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

logger.info("SmartTawsil application started")
