from .modules.clientexpediteur.model import ClientExp
from .modules.colis.model import Colis
from .modules.livreur.model import Livreur
from .modules.zone.model import Zone
from .modules.destinataire.model import Destinataire
from .modules.historiquelivraison.model import HistoriqueLivraison

from .core import Base, settings

__all__ = [
    "Base",
    "settings",
    "ClientExp",
    "Colis",
    "Livreur",
    "Zone",
    "Destinataire",
    "HistoriqueLivraison",
]