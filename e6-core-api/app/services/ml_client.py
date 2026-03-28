"""
services/ml_client.py — Cliente do módulo de ML (PyTorch)

Envia os dados do resultado de exame para o módulo de inteligência artificial
que vai processar a imagem médica (geração, análise, etc.).

Como o módulo ML ainda será desenvolvido, este cliente já está preparado
para se conectar quando estiver pronto — basta ativar ML_ENABLED=true no .env.
Enquanto isso, registra o status como "disabled" sem bloquear o fluxo principal.
"""

import logging
from typing import Any, Dict, Optional

import httpx

from app.config import settings
from app.models.result import MLStatus

logger = logging.getLogger(__name__)


async def send_to_ml(
    control_id: str,
    patient_id: str,
    exam_type_code: str,
    exam_type_description: str,
    observation_value: Optional[str],
    result_id: str,
) -> tuple[MLStatus, Optional[Dict[str, Any]]]:
    """
    Envia dados do resultado para o módulo ML processar.

    Retorna:
        (MLStatus.COMPLETED, resultado_dict) → ML processou com sucesso
        (MLStatus.FAILED, None)              → ML retornou erro
        (MLStatus.DISABLED, None)            → ML desativado nas configurações
    """
    if not settings.ML_ENABLED:
        logger.debug(
            f"[{control_id}] ML desativado (ML_ENABLED=false) — "
            f"ative quando o módulo PyTorch estiver pronto."
        )
        return MLStatus.DISABLED, None

    # Monta o payload no formato que o e6-ml espera.
    # image_b64 é opcional: se não vier uma imagem real do PACS,
    # o módulo ML gera uma imagem de demonstração automaticamente.
    payload = {
        "result_id":  result_id,
        "patient_id": patient_id,
        "exam_type":  exam_type_description or exam_type_code or "XRAY",
        "image_b64":  None,   # Futuro: substituir pela imagem real do PACS
    }

    try:
        async with httpx.AsyncClient(timeout=settings.ML_API_TIMEOUT) as client:
            response = await client.post(settings.ML_API_URL, json=payload)
            response.raise_for_status()
            ml_result = response.json()
            logger.info(
                f"[{control_id}] ML processou com sucesso — "
                f"HTTP {response.status_code}"
            )
            return MLStatus.COMPLETED, ml_result

    except httpx.TimeoutException:
        logger.error(
            f"[{control_id}] Timeout no módulo ML "
            f"(limite: {settings.ML_API_TIMEOUT}s)"
        )
        return MLStatus.FAILED, None

    except httpx.HTTPStatusError as e:
        logger.error(
            f"[{control_id}] ML retornou erro HTTP {e.response.status_code}: "
            f"{e.response.text[:200]}"
        )
        return MLStatus.FAILED, None

    except httpx.RequestError as e:
        logger.error(
            f"[{control_id}] Não foi possível conectar ao módulo ML "
            f"({settings.ML_API_URL}): {e}"
        )
        return MLStatus.FAILED, None
