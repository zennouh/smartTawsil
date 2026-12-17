# run app: uvicorn app.main:app --reload
# mirror edit: alembic revision --autogenerate -m "message"
# apply migration: alembic upgrade head
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.core import SmartTawsilException,logging_setup
import logging


logging_setup()

logger = logging.getLogger(__name__)

app = FastAPI()

logger.info("Smart Tawsile application started")


@app.get("/")
async def root():
    return {"message": "Smart Tawsil API is running"}

@app.exception_handler(Exception)
async def handler(
    request: Request,
    exc: Exception
):
    return JSONResponse(
        status_code=500,
          content={
            "error": True,
            "message": str(exc)
        }
    )