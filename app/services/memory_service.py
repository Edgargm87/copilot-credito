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
                # Verificamos la conexión inmediatamente
                self.redis_client.ping()
                self.enabled = True
                logger.info("Conexión con Redis establecida exitosamente.")
            except Exception as e:
                logger.error(f"Fallo crítico al conectar con Redis: {e}")
                self.enabled = False

    def get_history(self, session_id: str, limit: int = 10) -> List[Dict[str, str]]:
        """
        Recupera el historial de conversación de Redis.
        Si Redis falla, devuelve una lista vacía para no interrumpir el flujo.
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
            logger.error(f"Error al leer historial de Redis (session_id: {session_id}): {e}")
            return []

    def add_message(self, session_id: str, role: str, content: str):
        """
        Guarda un nuevo mensaje en el historial y resetea el TTL (tiempo de vida).
        Si Redis falla, loguea el error pero permite continuar.
        """
        if not self.enabled or not session_id:
            return

        key = f"chat:{session_id}"
        message = json.dumps({"role": role, "content": content})
        
        try:
            # Operaciones en una sola transacción o bloque para asegurar el TTL
            self.redis_client.lpush(key, message)
            self.redis_client.ltrim(key, 0, 14)
            self.redis_client.expire(key, settings.redis_ttl)
        except Exception as e:
            logger.error(f"Error al guardar mensaje en Redis (session_id: {session_id}): {e}")

    def clear_history(self, session_id: str):
        """
        Borra manualmente el historial de una sesión.
        """
        if not self.enabled or not session_id:
            return

        try:
            self.redis_client.delete(f"chat:{session_id}")
            logger.info(f"Historial de sesión {session_id} eliminado.")
        except Exception as e:
            logger.error(f"Error al eliminar historial en Redis (session_id: {session_id}): {e}")

# Instancia singleton
memory_service = MemoryService()
