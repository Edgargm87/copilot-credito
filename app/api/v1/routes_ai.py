from app.schemas.base_response import StandardResponse
from fastapi import APIRouter, HTTPException, Request
from app.schemas.ai import AIPromptRequest, AIAnalysisRequest, AIResponse
from app.services.ai_service import ai_service
from app.services.memory_service import memory_service
from app.core.config import settings
from app.core.prompts import load_remote_prompts
import time

router = APIRouter()

@router.delete("/chat/{session_id}", summary="Limpiar historial de chat")
async def clear_chat(session_id: str):
    """Borra permanentemente el historial de Redis para una sesión específica."""
    memory_service.clear_history(session_id)
    return {"message": f"Historial de la sesión {session_id} eliminado correctamente"}

@router.post("/prompts/reload", summary="Recargar prompts desde GitHub")
async def reload_prompts():
    """Forzar la recarga de los prompts desde la URL configurada en GitHub."""
    await load_remote_prompts()
    return {"message": "Sincronización con GitHub completada"}

@router.post("/generate", response_model=AIResponse, summary="Pruebas rápidas (Texto libre)")
async def generate_ai_text(request: AIPromptRequest):
    """Endpoint para pruebas rápidas sin contexto ni reglas predefinidas."""
    try:
        response_text = ai_service.generate_response(prompt=request.prompt, max_tokens=request.max_tokens)
        return AIResponse(response=response_text, model_used=settings.bedrock_model_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post(
    "/analyze", 
    response_model=StandardResponse[AIResponse], 
    summary="Playground de Análisis (Flexible)",
    description="Endpoint versátil para probar prompts, metadatos variables y archivos adjuntos."
)
async def analyze_structured(request: AIAnalysisRequest, http_request: Request):
    """
    Este endpoint funciona como un sandbox. 
    Permite enviar cualquier estructura en 'metadata' para probar la respuesta de la IA.
    """
    # Llamada al servicio con la lógica robustecida
    response_text = ai_service.analyze_with_context(
        task_id=request.task_id,
        metadata=request.metadata,
        attachments=request.attachments,
        user_input=request.user_input,
        session_id=request.session_id
    )

    # Calcular el tiempo de ejecución
    start_time = getattr(http_request.state, "start_time", time.time())
    duration = time.time() - start_time

    # Retornar la respuesta con el tiempo de ejecución
    return StandardResponse[AIResponse](
        data=AIResponse(
            response=response_text, 
            model_used=settings.bedrock_model_id,
            session_id=request.session_id
        ),
        meta={
            "elapsed_time_ms": round(duration * 1000, 2),
            "api_version": "1.0.0"
        }
    )
