from fastapi import FastAPI
from fastapi.responses import JSONResponse
from app.core import SmartTawsilException,logging_setup
import logging


logging_setup()

logger = logging.getLogger(__name__)

app = FastAPI()

logger.info("Smart Tawsile application started")


@app.exception_handler(SmartTawsilException)
async def handler(
    exc: SmartTawsilException
):
    return JSONResponse(
        status_code=exc.status_code,
          content={
            "error": True,
            "message": exc.message
        }
    )