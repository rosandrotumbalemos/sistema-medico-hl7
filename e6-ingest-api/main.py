"""
main.py — Ponto de entrada da E6 Ingest API

Inicializa a aplicação FastAPI, conecta ao banco de dados
e registra as rotas disponíveis.
"""

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.routes import router

# Configuração do sistema de logs (aparece no terminal ao rodar)
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Executado na inicialização e no encerramento da API.
    Na inicialização: garante que as tabelas do banco existem.
    """
    logger.info("Iniciando E6 Ingest API...")
    await init_db()
    logger.info("Banco de dados pronto. API disponível para receber mensagens.")
    yield
    logger.info("E6 Ingest API encerrada.")


app = FastAPI(
    title="E6 Ingest API",
    description=(
        "API de entrada para mensagens HL7 v2.x do sistema médico E6.\n\n"
        "Recebe mensagens do Listener MLLP, salva no banco PostgreSQL "
        "e repassa para a Core API para processamento."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",      # Documentação interativa em /docs
    redoc_url="/redoc",    # Documentação alternativa em /redoc
)

# Permite que outros serviços (frontend, Core API) chamem esta API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registra todas as rotas com o prefixo /api/v1
app.include_router(router, prefix="/api/v1")


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=False,
        log_level=settings.LOG_LEVEL.lower(),
    )
