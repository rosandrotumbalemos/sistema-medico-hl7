"""
main.py — Ponto de entrada do módulo E6 ML

Este serviço recebe imagens de raio-X e retorna:
  1. Segmentação de pulmões (máscara U-Net)
  2. Imagem realçada (Enhancement)

Porta padrão: 8002
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api.ml import router as ml_router

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Executado na inicialização do servidor."""
    logger.info("🧠 E6 ML Service iniciando na porta %s", settings.APP_PORT)
    logger.info("   Segmentador demo_mode=%s", True)  # será atualizado ao importar
    yield
    logger.info("🛑 E6 ML Service encerrado.")


app = FastAPI(
    title="E6 ML Service",
    description="Segmentação de pulmões e realce de raio-X via PyTorch",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ml_router, prefix="/api/v1/ml", tags=["ML"])


@app.get("/api/v1/health")
async def health():
    return {"status": "ok", "service": "e6-ml"}


if __name__ == "__main__":
    import uvicorn
    print(f"\n🧠 E6 ML Service iniciado em http://localhost:{settings.APP_PORT}")
    print("   Endpoints:")
    print("     POST /api/v1/ml/process  — processar resultado (base64)")
    print("     POST /api/v1/ml/analyze  — analisar imagem (upload)")
    print("     GET  /api/v1/ml/status   — estado dos modelos\n")
    uvicorn.run(app, host="0.0.0.0", port=settings.APP_PORT, log_level=settings.LOG_LEVEL)
