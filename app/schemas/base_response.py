# app/schemas/base_response.py
from pydantic import BaseModel
from typing import Generic, TypeVar, Optional, Dict, Any

# T es un tipo genérico: puede ser un AIResponse, una lista, o un simple string.
T = TypeVar('T')

class StandardResponse(BaseModel, Generic[T]):
    """
    Envase universal para todas las respuestas exitosas de la API.
    """
    success: bool = True
    data: T
    message: str = "Operación exitosa"
    meta: Optional[Dict[str, Any]] = None