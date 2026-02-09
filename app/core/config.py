# app/core/config.py

from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Configuración central de la app.

    Lee valores desde variables de entorno y/o archivo .env.
    """
    secret_key: str
    database_url: str = "sqlite:///./service.db"
    access_token_expire_minutes: int = 30
    
    # General Config
    environment: str = "development"
    log_level: str = "INFO"
    # Orígenes CORS permitidos (string separada por comas o '*')
    cors_allow_origins: str = "*"   # por defecto: todos (desarrollo)

    # AWS Bedrock Config
    aws_access_key_id: str = "your_access_key"
    aws_secret_access_key: str = "your_secret_key"
    aws_region: str = "us-east-1"
    bedrock_model_id: str = "anthropic.claude-3-sonnet-20240229-v1:0"
    
    # Remote Prompts
    prompts_url: str = "" # URL al raw de GitHub del archivo prompts.json

    # Redis Config
    redis_url: str = "" # rediss://:password@endpoint:port (Upstash o Local)
    redis_ttl: int = 1800 # 30 minutos por defecto

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    """
    Usamos lru_cache para que Settings se instancie una sola vez
    (pattern recomendado por la propia doc de FastAPI).
    """
    return Settings()


# Instancia global cómoda para importar directamente
settings = get_settings()
