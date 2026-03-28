"""
forwarder.py — Repasse de mensagens para a Core API (E6-2)

Após salvar a mensagem no banco, este módulo a envia para a próxima
etapa do sistema (E6 Core API), que vai processar e distribuir os dados
para o banco principal, o frontend e o módulo de ML.
"""

import logging
from typing import Any, Dict, Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


async def forward_to_core_api(
    control_id: str,
    message_type: str,
    event_type: str,
    patient_id: Optional[str],
    parsed_data: Dict[str, Any],
    raw_hl7: str,
) -> bool:
    """
    Envia os dados processados da mensagem HL7 para a Core API.

    Retorna:
        True  → repasse feito com sucesso
        False → falha no repasse (Core API indisponível ou retornou erro)

    Em caso de falha, a mensagem já está salva no banco com status
    'forward_failed', permitindo reprocessamento futuro.
    """
    if not settings.FORWARD_TO_CORE:
        logger.info(f"[{control_id}] Repasse para Core API desativado (FORWARD_TO_CORE=false).")
        return True

    payload = {
        "control_id": control_id,
        "message_type": message_type,
        "event_type": event_type,
        "patient_id": patient_id,
        "parsed_data": parsed_data,
        "raw_hl7": raw_hl7,
    }

    try:
        async with httpx.AsyncClient(timeout=settings.CORE_API_TIMEOUT) as client:
            response = await client.post(settings.CORE_API_URL, json=payload)
            response.raise_for_status()
            logger.info(
                f"[{control_id}] Repassado para Core API com sucesso — "
                f"HTTP {response.status_code}"
            )
            return True

    except httpx.HTTPStatusError as e:
        logger.error(
            f"[{control_id}] Core API retornou erro HTTP {e.response.status_code}: "
            f"{e.response.text[:200]}"
        )
        return False

    except httpx.TimeoutException:
        logger.error(
            f"[{control_id}] Timeout ao tentar repassar para Core API "
            f"(limite: {settings.CORE_API_TIMEOUT}s)"
        )
        return False

    except httpx.RequestError as e:
        logger.error(
            f"[{control_id}] Não foi possível conectar à Core API ({settings.CORE_API_URL}): {e}"
        )
        return False
