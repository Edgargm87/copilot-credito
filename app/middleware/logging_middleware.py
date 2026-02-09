# app/middleware/logging_middleware.py
import time
import logging
from fastapi import Request

logger = logging.getLogger("app.middleware")

async def log_request_time(request: Request, call_next):
    """
    Middleware que mide y registra el tiempo de ejecución de cada endpoint.
    """
    # 1. GUARDAR EN EL STATE (Indispensable para que la ruta lo vea)
    # Esto ocurre ANTES de entrar a la ruta
    request.state.start_time = time.time() 
    
    # 2. CONTINUAR CON LA PETICIÓN
    response = await call_next(request)
    
    # 3. CÁLCULOS POST-RESPUESTA (Para el logger)
    process_time = time.time() - request.state.start_time
    
    logger.info(
        f"Path: {request.url.path} | "
        f"Status: {response.status_code} | "
        f"Duration: {process_time:.4f}s"
    )
    
    response.headers["X-Process-Time"] = str(process_time)
    
    return response