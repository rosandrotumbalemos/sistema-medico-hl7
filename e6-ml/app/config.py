"""
config.py — Configurações do módulo ML

Lê variáveis do arquivo .env (ou do ambiente Docker).
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_PORT: int = 8002
    LOG_LEVEL: str = "info"

    # Segurança: chave para validar que a requisição vem da Core API
    ML_API_KEY: str = "ml-internal-key-change-in-production"

    # Tamanho máximo de imagem aceito (bytes) — padrão 20 MB
    MAX_IMAGE_SIZE: int = 20 * 1024 * 1024

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
