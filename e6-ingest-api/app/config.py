"""
config.py — Configurações da E6 Ingest API

Lê as variáveis de ambiente para configurar a aplicação.
Isso permite trocar banco de dados, URLs e portas sem alterar o código.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # --- Banco de dados PostgreSQL ---
    # Onde os dados das mensagens HL7 serão salvos
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/e6_ingest"

    # --- Core API (E6-2) ---
    # Para onde a mensagem é repassada após ser salva
    CORE_API_URL: str = "http://localhost:8001/api/v1/hl7/process"
    CORE_API_TIMEOUT: float = 10.0
    # Se False, a mensagem é salva mas NÃO repassada (útil para testes)
    FORWARD_TO_CORE: bool = True

    # --- Configurações do servidor ---
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"


settings = Settings()
