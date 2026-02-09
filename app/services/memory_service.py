# app/services/memory_service.py

import redis
import json
import logging
import certifi
from typing import List, Dict, Any
from app.core.config import settings

logger = logging.getLogger(__name__)

class MemoryService:
    def __init__(self):
        """
        Inicializa la conexión con Redis.
        Si no hay redis_url, el servicio operará en modo 'desactivado'.
        """
        self.enabled = False
        if settings.redis_url:
            try:
                # Optimizamos la conexión para que sea más robusta
                self.redis_client = redis.from_url(
                    settings.redis_url, 
                    decode_responses=True,
                    ssl_ca_certs=certifi.where(),
                    # Configuraciones de robustez:
                    socket_timeout=5.0,
                    socket_keepalive=True,
                    retry_on_timeout=True,
                    health_check_interval=30
                )
                self.enabled = True
                logger.info("Conexión con Redis establecida exitosamente.")
            except Exception as e:
                logger.error(f"Error conectando a Redis: {e}")

    def get_history(self, session_id: str, limit: int = 10) -> List[Dict[str, str]]:
        """
        Recupera el historial de conversación de Redis.
        """
        if not self.enabled or not session_id:
            return []

        key = f"chat:{session_id}"
        try:
            # Obtenemos los últimos 'limit' mensajes
            messages = self.redis_client.lrange(key, 0, limit - 1)
            # Los mensajes se guardan como string JSON, hay que decodificarlos
            # Los invertimos porque lrange los trae del más nuevo al más viejo
            return [json.loads(m) for m in reversed(messages)]
        except Exception as e:
            logger.error(f"Error leyendo de Redis: {e}")
            return []

    def add_message(self, session_id: str, role: str, content: str):
        """
        Guarda un nuevo mensaje en el historial y resetea el TTL (tiempo de vida).
        """
        if not self.enabled or not session_id:
            return

        key = f"chat:{session_id}"
        message = json.dumps({"role": role, "content": content})
        
        try:
            # Guardamos a la izquierda de la lista (más nuevo primero)
            self.redis_client.lpush(key, message)
            # Mantenemos la lista corta (ej: últimos 15 para tener margen)
            self.redis_client.ltrim(key, 0, 14)
            # Reiniciamos el tiempo de expiración (30 min)
            self.redis_client.expire(key, settings.redis_ttl)
        except Exception as e:
            logger.error(f"Error escribiendo en Redis: {e}")

    def clear_history(self, session_id: str):
        """
        Borra manualmente el historial de una sesión.
        """
        if self.enabled and session_id:
            self.redis_client.delete(f"chat:{session_id}")

# Instancia singleton
memory_service = MemoryService()
