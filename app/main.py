from fastapi import FastAPI
from app.core.logging import setup_logging
from app.core.config import settings
import logging
setup_logging()

logger = logging.getLogger(__name__)
app = FastAPI(title=settings.app_name)

logger.debug("Application startup in DEBUG mode")
logger.info("Application startup")


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "environment": settings.environment,
    }

