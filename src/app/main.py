import logging

from fastapi import Depends, FastAPI

from app.core import (
    SDMSException,
    general_exception_handler,
    logging_setup,
    sdms_exception_handler,
)
from app.core.authorization import get_gestionnaire

# Register all ORM models before configuring routes.
from app.modules.chatbot.router import router as chatbot_router
from app.modules.clients.models import ClientExpediteur  # noqa: F401
from app.modules.clients.router import router as clients_router
from app.modules.colis.models import Colis  # noqa: F401
from app.modules.colis.router import (
    # client_router as colis_client_router,
    gestion_router as colis_gestion_router,
    livreur_router as colis_livreur_router,
    suivi_router,
    user_colis_router,
    utilisateur_colis_router,
)
from app.modules.destinataires.models import Destinataire  # noqa: F401
from app.modules.destinataires.router import router as destinataires_router
from app.modules.historiques.models import HistoriqueLivraison  # noqa: F401
from app.modules.historiques.router import router as historiques_router
from app.modules.livreurs.models import Livreur  # noqa: F401
from app.modules.livreurs.router import router as livreurs_router
from app.modules.utilisateurs.models import Utilisateur  # noqa: F401
from app.modules.utilisateurs.router import (
    auth_router,
    router as utilisateurs_router,
)
from app.modules.zones.models import Zone  # noqa: F401
from app.modules.zones.router import router as zones_router

logging_setup()
logger = logging.getLogger(__name__)

app = FastAPI(title="SmartLogi SDMS API")

# Public routers
app.include_router(auth_router)
app.include_router(suivi_router)
app.include_router(chatbot_router)

# Mixed-role routers (route-level dependencies inside each router)
app.include_router(zones_router)
app.include_router(destinataires_router)
app.include_router(utilisateurs_router)

# Owner-scoped & authenticated user parcel routers (register user_colis_router before gestion_router)
app.include_router(user_colis_router)
app.include_router(utilisateur_colis_router)
# app.include_router(colis_client_router)
app.include_router(colis_livreur_router)

# Manager-only routers
manager_only = [Depends(get_gestionnaire)]
app.include_router(clients_router, dependencies=manager_only)
app.include_router(livreurs_router, dependencies=manager_only)
app.include_router(colis_gestion_router, dependencies=manager_only)
app.include_router(historiques_router, dependencies=manager_only)

app.add_exception_handler(SDMSException, sdms_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

logger.info("SmartLogi SDMS application started")
