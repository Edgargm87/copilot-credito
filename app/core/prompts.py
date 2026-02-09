# app/core/prompts.py

import httpx
import logging
from typing import Dict, Any, Optional
from app.core.config import settings

logger = logging.getLogger(__name__)

# --- RESPALDO LOCAL (Fallback) ---
# Si GitHub falla o no hay conexión, se usarán estos valores.
LOCAL_PROMPT_LIBRARY: Dict[str, Dict[str, Any]] = {
    "credit_analysis": {
        "system_prompt": (
            "Eres un analista de riesgo crediticio senior de una institución financiera líder. "
            "Tu objetivo es evaluar la viabilidad de una solicitud de crédito basándote en datos "
            "estructurados y documentos adjuntos. Debes ser objetivo, profesional y detallado."
        ),
        "user_template": (
            "Por favor, analiza la siguiente solicitud de crédito:\n\n"
            "DATOS DEL CLIENTE:\n{metadata}\n\n"
            "MENSAJE ADICIONAL:\n{user_input}\n\n"
            "INSTRUCCIONES:\n"
            "1. Evalúa la capacidad de pago basándote en los ingresos y deudas.\n"
            "2. Identifica posibles banderas rojas en los documentos adjuntos (si existen).\n"
            "3. Da un veredicto: APROBADO, RECHAZADO o REQUIERE REVISIÓN MANUAL.\n"
            "4. Justifica tu decisión en español de forma concisa (máx {max_tokens} tokens)."
        ),
        "max_tokens": 800
    },
    "document_extraction": {
        "system_prompt": (
            "Eres un experto en procesamiento inteligente de documentos (IDP). "
            "Tu tarea es extraer información precisa de imágenes o PDFs de documentos de identidad, "
            "comprobantes de ingresos o estados de cuenta."
        ),
        "user_template": (
            "Extrae los campos clave del documento adjunto. Si hay datos en el JSON de referencia {metadata}, "
            "valida que coincidan con el documento. Responde únicamente en formato JSON (máx {max_tokens} tokens)."
        ),
        "max_tokens": 1000
    },
    "general_chat": {
        "system_prompt": (
            "Eres un asistente virtual experto en finanzas. "
            "Tus respuestas deben ser siempre completas, breves y directas. "
            "Asegúrate de cerrar siempre tus ideas con un punto final antes de alcanzar los límites de espacio."
        ),
        "user_template": (
            "INSTRUCCIONES:\n"
            "1. Responde siempre en español.\n"
            "2. Responde de manera breve y directa, intentando no exceder los {max_tokens} tokens.\n\n"
            "PREGUNTA DEL USUARIO:\n"
            "{user_input}"
        ),
        "max_tokens": 150
    }
}

# Variable en memoria para los prompts activos
_REMOTE_PROMPT_LIBRARY: Dict[str, Any] = {}

async def load_remote_prompts():
    """
    Intenta descargar los prompts desde la URL configurada en GitHub.
    Si falla, mantiene los que ya estaban o usa los locales.
    """
    global _REMOTE_PROMPT_LIBRARY
    
    if not settings.prompts_url:
        logger.info("No se configuró PROMPTS_URL. Usando biblioteca local.")
        return

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(settings.prompts_url)
            response.raise_for_status()
            data = response.json()
            
            # Validación básica de estructura
            if isinstance(data, dict) and len(data) > 0:
                _REMOTE_PROMPT_LIBRARY = data
                logger.info(f"Prompts remotos actualizados. Ejemplo (general_chat max_tokens): {data.get('general_chat', {}).get('max_tokens')}")
            else:
                logger.warning("El JSON de GitHub no tiene el formato esperado.")
    
    except Exception as e:
        logger.error(f"Error cargando prompts desde GitHub: {str(e)}. Se mantendrán los actuales.")

def get_prompt_config(task_id: str) -> Dict[str, Any]:
    """
    Obtiene la configuración buscando primero en la biblioteca remota (caché)
    y luego en el respaldo local.
    """
    # 1. Buscar en memoria (GitHub)
    config = _REMOTE_PROMPT_LIBRARY.get(task_id)
    
    # 2. Si no está en memoria, buscar en el respaldo local
    if not config:
        config = LOCAL_PROMPT_LIBRARY.get(task_id, LOCAL_PROMPT_LIBRARY["general_chat"])
        
    return config
