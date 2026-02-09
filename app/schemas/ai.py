from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Union

class AIPromptRequest(BaseModel):
    """Esquema original para pruebas rápidas."""
    prompt: str = Field(..., example="¿Cómo puedo mejorar mi score crediticio?")
    max_tokens: int = Field(default=500, le=4096)

class FileAttachment(BaseModel):
    """Esquema para archivos adjuntos (Base64)."""
    type: str = Field(..., description="MIME type: image/jpeg, image/png, application/pdf")
    name: str = Field(..., description="Nombre del archivo")
    data: str = Field(..., description="Contenido en Base64 del archivo")

class AIAnalysisRequest(BaseModel):
    """Esquema profesional para análisis estructurado."""
    task_id: str = Field(..., example="credit_analysis")
    user_input: Optional[str] = Field(None, description="Mensaje directo del usuario o pregunta")
    metadata: Optional[Dict[str, Any]] = Field(default={}, description="Datos JSON de Java/Spring Boot")
    attachments: Optional[List[FileAttachment]] = Field(default=[])
    session_id: Optional[str] = Field(None, description="ID para mantener historial de chat")

class AIResponse(BaseModel):
    """Esquema único para respuestas de IA."""
    response: str
    model_used: str
    session_id: Optional[str] = None
