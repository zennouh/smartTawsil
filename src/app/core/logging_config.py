from pathlib import Path
import os
import logging
from logging.handlers import RotatingFileHandler



LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

Log_FILE = os.path.join(LOG_DIR, "smartT.log")

LOG_FORMAT = (
    "%(asctime)s | %(levelname)-8s | "
    "%(name)s | %(message)s"
)

formatter = logging.Formatter(LOG_FORMAT)


# for console
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)


# for files "*.log"
rotate_handler = RotatingFileHandler(
    Log_FILE,
    maxBytes=5* 1024 * 1024,
    encoding="utf-8",
    backupCount=5
)

rotate_handler.setFormatter(formatter)


def logging_setup():
    logging.basicConfig(
        level=logging.INFO,
        handlers=[
            console_handler, 
            rotate_handler, 
        ],
        force= True
    )