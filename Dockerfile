# Imagen base ligera de Python
FROM python:3.11-slim

# Evitar que Python genere .pyc y buffer de stdout
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 2. Crear un usuario de sistema sin privilegios para ejecutar la app
RUN addgroup --system appgroup && adduser --system --group appuser

# Directorio de trabajo
WORKDIR /app

# Instalar dependencias del sistema y limpiar cache en la misma capa para reducir peso
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements primero para aprovechar cache de Docker
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el código de la aplicación
COPY app ./app

# 3. Cambiar la propiedad de la carpeta /app al usuario no-root
RUN chown -R appuser:appgroup /app

# Cambiar al usuario no-root antes de ejecutar
USER appuser

# Exponer el puerto
EXPOSE 8000

# Comando por defecto
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]