import json
import boto3
import base64
import logging
from botocore.exceptions import ClientError
from fastapi import HTTPException
from app.core.config import settings
from app.core.prompts import get_prompt_config
from app.services.memory_service import memory_service
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class AIService:
    """
    Servicio de orquestación para Inteligencia Artificial generativa.
    
    Esta clase gestiona la comunicación con AWS Bedrock utilizando la Converse API,
    el procesamiento de archivos multimodales (PDF/Imágenes) y la persistencia
    de contexto conversacional en Redis.
    """

    def __init__(self):
        """
        Inicializa el cliente de AWS Bedrock Runtime.
        
        Utiliza las credenciales y región configuradas en el entorno (settings) 
        para establecer la conexión con el servicio de inferencia.
        """
        try:
            self.client = boto3.client(
                service_name="bedrock-runtime",
                region_name=settings.aws_region,
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key
            )
            self.model_id = settings.bedrock_model_id
        except Exception as e:
            logger.error(f"Error de inicialización en Bedrock: {e}")
            raise RuntimeError("No se pudo establecer conexión con AWS Bedrock.")

    def generate_response(self, prompt: str, max_tokens: int = 500) -> str:
        """
        Genera una respuesta de texto simple (Sin contexto de sesión).
        
        Ideal para pruebas rápidas o tareas 'one-shot' que no requieren historial
        ni procesamiento de archivos adjuntos.

        Args:
            prompt (str): Texto o pregunta enviada por el usuario.
            max_tokens (int, opcional): Límite máximo de tokens para la respuesta. 
                Por defecto es 500.

        Returns:
            str: Contenido textual generado por el modelo de IA.
        """
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": [{"type": "text", "text": prompt}]}]
        })
        try:
            response = self.client.invoke_model(body=body, modelId=self.model_id)
            response_body = json.loads(response.get("body").read())
            return response_body.get("content", [{}])[0].get("text", "")
        except Exception as e:
            logger.error(f"Error en generate_response: {e}")
            return f"Error: {str(e)}"

    def analyze_with_context(
        self, 
        task_id: str, 
        metadata: Dict[str, Any], 
        attachments: List[Any],
        user_input: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> str:
        """
        Realiza un análisis estructurado utilizando prompts del sistema y memoria.
        
        Este es el método principal para el Copilot de Crédito. Combina plantillas
        remotas, datos del negocio, archivos adjuntos e historial de chat.

        Args:
            task_id (str): Identificador de la tarea (ej. 'credit_analysis'). 
                Determina qué prompt del sistema y plantilla se cargarán.
            metadata (Dict[str, Any]): Diccionario con datos del negocio (ej. info del 
                cliente desde Java/Spring Boot) que se inyectarán en el prompt.
            attachments (List[FileAttachment]): Lista de objetos con archivos en Base64. 
                Soporta 'application/pdf' e imágenes ('image/jpeg', 'image/png').
            user_input (str, opcional): Pregunta o comentario adicional del usuario 
                que complementa los datos de metadata.
            session_id (str, opcional): ID único de sesión. Si se proporciona, el método 
                recuperará el historial de Redis y guardará la nueva interacción.

        Returns:
            str: Respuesta analítica generada por la IA.

        Raises:
            HTTPException: 400 si un archivo es inválido, 502 si falla Bedrock, 
                o 500 para errores internos.
        """
        config = get_prompt_config(task_id)
        system_prompt = config["system_prompt"]
        max_tokens_backend = config.get("max_tokens", 1000)
        
        # 1. Recuperación de historial desde el servicio de memoria (Redis)
        history = memory_service.get_history(session_id)
        is_follow_up = len(history) > 0 # Detectamos si ya existe una conversación previa
        
        # 2. Formateo INTELIGENTE del mensaje para ahorro de tokens (Cost Optimization)
        # Si es un seguimiento (follow-up), no repetimos toda la metadata para ahorrar dinero en tokens.
        # La IA ya tiene los datos técnicos en los mensajes anteriores del historial.
        if is_follow_up and user_input:
            user_text = f"NUEVA CONSULTA SOBRE EL CASO: {user_input}"
        else:
            # Si es el primer mensaje, inyectamos toda la metadata y el template de instrucciones
            user_text = config["user_template"].format(
                metadata=json.dumps(metadata, indent=2),
                user_input=user_input or "",
                max_tokens=max_tokens_backend
            )

        # 3. Preparación de contenido para AWS Bedrock (Multimodal)
        # IMPORTANTE: Estos adjuntos (bytes) SOLO se envían a la IA, NUNCA se guardan en Redis.
        current_content = [{"text": user_text}]
        
        # Procesamiento y validación de archivos multimodales
        for adj in attachments:
            try:
                if not adj.data:
                    raise ValueError(f"Contenido vacío en {adj.name}")

                file_bytes = base64.b64decode(adj.data)
                
                if "application/pdf" in adj.type:
                    current_content.append({
                        "document": {
                            "name": adj.name[:20].replace(".", "_"),
                            "format": "pdf",
                            "source": {"bytes": file_bytes}
                        }
                    })
                elif "image" in adj.type:
                    format_img = adj.type.split("/")[-1]
                    if format_img == "jpg": format_img = "jpeg"
                    current_content.append({
                        "image": {
                            "format": format_img,
                            "source": {"bytes": file_bytes}
                        }
                    })
            except Exception as e:
                logger.error(f"Error procesando adjunto {adj.name}: {e}")
                raise HTTPException(status_code=400, detail=f"Archivo '{adj.name}' no válido.")

        # 4. Construcción del payload para Converse API (Historial + Mensaje Actual)
        messages = []
        for h in history:
            messages.append({"role": h["role"], "content": [{"text": h["content"]}]})
        
        messages.append({"role": "user", "content": current_content})
        
        try:
            # Llamada a AWS Bedrock utilizando Converse API
            response = self.client.converse(
                modelId=self.model_id,
                messages=messages,
                system=[{"text": system_prompt}],
                inferenceConfig={"maxTokens": max_tokens_backend, "temperature": 0}
            )
            
            assistant_response = response["output"]["message"]["content"][0]["text"]
            
            # 5. Persistencia de la conversación en Redis (SOLO TEXTO para eficiencia)
            # Guardamos el texto filtrado y la respuesta de la IA. Los binarios de los documentos 
            # quedan fuera de la memoria para evitar costos de almacenamiento y latencia.
            if session_id:
                memory_service.add_message(session_id, "user", user_text)
                memory_service.add_message(session_id, "assistant", assistant_response)
            
            return assistant_response

        except ClientError as e:
            raise HTTPException(status_code=502, detail=f"Error AWS: {e.response['Error']['Message']}")
        except Exception as e:
            raise HTTPException(status_code=500, detail="Error interno en el análisis de IA")

ai_service = AIService()