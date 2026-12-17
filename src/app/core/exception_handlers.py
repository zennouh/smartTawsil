from fastapi import Request
from fastapi.responses import JSONResponse

from .exceptions import SmartTawsilException
import logging 

logger = logging.getLogger(__name__)

async def smart_tawsil_exception_handler(
    request: Request,
    exc: SmartTawsilException
):
    logger.exception("Unhandled exception occurred")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message}
    )


async def general_exception_handler(
    request: Request,
    exc: Exception
):
    logger.exception("Unhandled exception occurred")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )