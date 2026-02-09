import time
from fastapi import Request

def get_elapsed_time(request: Request) -> float:
    """Calcula el tiempo transcurrido en milisegundos desde el inicio de la petición."""
    
    # Se usa getattr para obtener el tiempo de inicio de la petición
    # Si no existe, se toma el tiempo actual
    start_time = getattr(request.state, "start_time", time.time())
    return round((time.time() - start_time) * 1000, 2)