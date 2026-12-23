from enum import Enum


class UserRole(str, Enum):
    MANAGER = "MANAGER"
    DELIVERY_PERSON = "DELIVERY_PERSON"
    CLIENT = "CLIENT"
    RECIPIENT = "RECIPIENT"


class StatutEnum(str, Enum):
    CREE = "CREE"
    COLLECTE = "COLLECTE"
    EN_STOCK = "EN_STOCK"
    EN_TRANSIT = "EN_TRANSIT"
    LIVRE = "LIVRE"


class PrioriteEnum(str, Enum):
    BASSE = "BASSE"
    NORMALE = "NORMALE"
    HAUTE = "HAUTE"
