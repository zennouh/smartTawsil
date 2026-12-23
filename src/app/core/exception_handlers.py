import logging

from fastapi import Request
from fastapi.responses import JSONResponse

from .exceptions import SmartTawsilException

logger = logging.getLogger(__name__)


async def smart_tawsil_exception_handler(
    request: Request,
    exc: SmartTawsilException,
) -> JSONResponse:
    if exc.status_code >= 500:
        logger.exception("Application error on %s %s", request.method, request.url.path)
    else:
        logger.warning(
            "Request rejected (%s) on %s %s: %s",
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
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )
