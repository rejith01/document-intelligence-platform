from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from app.core.logging import setup_logging
from app.core.dependencies import get_settings
from app.core.security import get_current_user
from app.models.user import User
from app.core.config import settings
from app.api import document, auth
import logging
setup_logging()

logger = logging.getLogger(__name__)
app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://0.0.2:3000"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(document.router)
app.include_router(auth.router)

@app.get("/health")
def health(settings = Depends(get_settings)):
    return {
        "status": "ok",
        "environment": settings.environment,
    }

@app.get("/secure")
def secure_endpoint(user: User = Depends(get_current_user)):
    return {
        "message": "You are authenticated",
        "user": user,
    }
