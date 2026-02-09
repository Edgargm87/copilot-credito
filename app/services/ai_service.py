import json
import boto3
import base64
from botocore.exceptions import ClientError
from app.core.config import settings
from app.core.prompts import get_prompt_config
from app.services.memory_service import memory_service
from typing import List, Dict, Any, Optional

class AIService:
    def __init__(self):
        """
        Inicializa el cliente de AWS Bedrock.
        Se usa el cliente 'bedrock-runtime' para la Converse API.
        """
        self.client = boto3.client(
            service_name="bedrock-runtime",
            region_name=settings.aws_region,
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key
        )
        self.model_id = settings.bedrock_model_id

    def generate_response(self, prompt: str, max_tokens: int = 500) -> str:
        """
        Método original simplificado para pruebas rápidas.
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
        Método profesional usando Converse API.
        Soporta: System Prompts, JSON Metadata, Imágenes/PDFs e Historial (Redis).
        """
        config = get_prompt_config(task_id)
        system_prompt = config["system_prompt"]
        max_tokens_backend = config.get("max_tokens", 1000)
        
        # 1. Recuperar historial de Redis si hay session_id
        history = memory_service.get_history(session_id)
        
        # 2. Construir el mensaje actual del usuario
        user_text = config["user_template"].format(
            metadata=json.dumps(metadata, indent=2),
            user_input=user_input or "",
            max_tokens=max_tokens_backend
        )
        
        # 3. Guardar el mensaje del usuario en Redis ANTES de llamar a la IA
        memory_service.add_message(session_id, "user", user_text)

        # 4. Estructura de contenido multimodal para el mensaje actual
        current_content = [{"text": user_text}]
        
        # Agregar archivos adjuntos si existen
        for adj in attachments:
            try:
                file_bytes = base64.b64decode(adj.data)
                if "pdf" in adj.type:
                    current_content.append({
                        "document": {
                            "name": adj.name[:20].replace(".", "_"),
                            "format": "pdf",
                            "source": {"bytes": file_bytes}
                        }
                    })
                elif "image" in adj.type:
                    format_img = adj.type.split("/")[-1]
                    current_content.append({
                        "image": {
                            "format": format_img if format_img != "jpg" else "jpeg",
                            "source": {"bytes": file_bytes}
                        }
                    })
            except Exception as e:
                logger.error(f"Error procesando adjunto {adj.name}: {e}")

        # 5. Construir la lista completa de mensajes (Historial + Mensaje Actual)
        # Note: Converse API espera una lista de objetos con role y content.
        # El historial ya viene en ese formato.
        messages = []
        for h in history:
            messages.append({
                "role": h["role"],
                "content": [{"text": h["content"]}]
            })
        
        messages.append({
            "role": "user",
            "content": current_content
        })
        
        try:
            # La Converse API es mucho más limpia y estándar
            response = self.client.converse(
                modelId=self.model_id,
                messages=messages,
                system=[{"text": system_prompt}],
                inferenceConfig={
                    "maxTokens": max_tokens_backend + 50, 
                    "temperature": 0
                }
            )
            
            assistant_response = response["output"]["message"]["content"][0]["text"]
            
            # 6. Guardar la respuesta de la IA en Redis
            memory_service.add_message(session_id, "assistant", assistant_response)
            
            return assistant_response

        except ClientError as e:
            raise Exception(f"AWS Error: {e.response['Error']['Message']}")
        except Exception as e:
            raise e

ai_service = AIService()
