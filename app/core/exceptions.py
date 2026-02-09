# app/core/exceptions.py
from fastapi import Request, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
import time

def get_elapsed_time(request: Request) -> float:
    """Calcula el tiempo transcurrido desde el inicio de la petición."""
    start_time = getattr(request.state, "start_time", time.time())
    return round((time.time() - start_time) * 1000, 2)

async def http_exception_handler(request: Request, exc: HTTPException):
    """
    Maneja las excepciones HTTP (4xx, 5xx) controladas.
    """
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "data": None,   
            "error": {
                "code": "HTTP_ERROR",
                "message": exc.detail,
                "details": None
            },
            "meta": {
                "path": request.url.path,
                "elapsed_time_ms": get_elapsed_time(request)
            }
        }
    )

async def general_exception_handler(request: Request, exc: Exception):
    """
    Maneja errores inesperados (Bugs, 500).
    """
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "data": None,
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "Se produjo un error inesperado en el servidor.",
                "details": str(exc)
            },
            "meta": {
                "path": request.url.path,
                "elapsed_time_ms": get_elapsed_time(request),
                "timestamp": time.time()
            }
        }
    )

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Atrapa los errores de validación de Pydantic (422).
    """
    errors = exc.errors()
    # Tomamos el primer error para el mensaje de detalles
    error_detail = errors[0].get("msg") if errors else "Datos de entrada inválidos"
    
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "data": None,
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Los datos enviados no cumplen con los requisitos.",
                "details": error_detail 
            },
            "meta": {
                "path": request.url.path,
                "elapsed_time_ms": get_elapsed_time(request)
            }
        }
    )