# app/main.py

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
import logging
from app.core.config import settings
from app.core.exceptions import http_exception_handler, general_exception_handler, validation_exception_handler
from app.middleware.logging_middleware import log_request_time

# Configuración básica de logs controlada por .env
logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)

from app.api.v1.routes_health import router as health_router
from app.api.v1.routes_auth import router as auth_router
from app.api.v1.routes_ai import router as ai_router
from app.core.prompts import load_remote_prompts
from app.db.init_db import init_db

def create_app() -> FastAPI:
    app = FastAPI(title="FastAPI Service Template")

    @app.on_event("startup")
    async def startup_event():
        # Cargar prompts desde GitHub al arrancar
        await load_remote_prompts()
        # Inicializar BD
        init_db()

    # Implementar CORS
    if settings.cors_allow_origins == "*":
        origins = ["*"]
    else:
        origins = [
            o.strip()
            for o in settings.cors_allow_origins.split(",")
            if o.strip()
        ]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],    # puedes restringir en prod si quieres
        allow_headers=["*"],
    )


    # Middlewares
    app.middleware("http")(log_request_time)
    
    # Excepciones
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)

    # Routers
    app.include_router(health_router, prefix="/api/v1")
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(ai_router, prefix="/api/v1")

    return app


app = create_app()
