import logging

from fastapi import Request
from fastapi.responses import JSONResponse

from .exceptions import SDMSException

logger = logging.getLogger(__name__)


async def sdms_exception_handler(
    request: Request,
    exc: SDMSException,
) -> JSONResponse:
    if exc.status_code >= 500:
        logger.error("Erreur serveur (%s) sur %s %s: %s", exc.status_code, request.method, request.url.path, exc.message)
    else:
        logger.warning(
            "Requête refusée (%s) sur %s %s: %s",
            exc.status_code,
            request.method,
            request.url.path,
            exc.message,
        )

    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message},
        headers=exc.headers,
    )


async def general_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    logger.exception("Erreur technique non gérée sur %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Erreur interne du serveur"},
    )
