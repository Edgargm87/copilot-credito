from pydantic import BaseModel, Field, model_validator
from typing import Optional, List, Dict, Any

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
    """Esquema profesional para análisis estructurado con validación de integridad."""
    task_id: str = Field(..., example="credit_analysis")
    user_input: Optional[str] = Field(None, description="Mensaje directo del usuario o pregunta")
    metadata: Optional[Dict[str, Any]] = Field(default={}, description="Datos JSON de Java/Spring Boot")
    attachments: Optional[List[FileAttachment]] = Field(default=[])
    session_id: Optional[str] = Field(None, description="ID para mantener historial de chat")

    @model_validator(mode='after')
    def check_at_least_one_input(self) -> 'AIAnalysisRequest':
        """
        Valida que la petición no llegue vacía. 
        Debe contener al menos una pregunta (user_input) o datos técnicos (metadata).
        """
        # Verificamos si ambos están vacíos o nulos
        user_text = self.user_input.strip() if self.user_input else None
        
        if not user_text and not self.metadata:
            raise ValueError(
                "Petición incompleta: Debes proporcionar 'user_input' o 'metadata' "
                "para realizar el análisis."
            )
        return self

class AIResponse(BaseModel):
    """Esquema único para respuestas de IA."""
    response: str
    model_used: str
    session_id: Optional[str] = None