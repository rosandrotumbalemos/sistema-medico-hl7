"""
api/ingest.py — Rota de recebimento da Ingest API

POST /hl7/process → chamado pela Ingest API após salvar a mensagem.
Esta rota NÃO exige autenticação JWT — ela é chamada internamente,
não pelo usuário final.

Ao receber:
1. Distribui os dados nas tabelas certas (paciente, exame ou resultado)
2. Aciona o módulo de ML se for um resultado de exame
"""

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.result import MLStatus
from app.schemas.ingest import HL7ProcessRequest
from app.services.ml_client import send_to_ml
from app.services.processor import process_order, process_result

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Ingest Interno"])

SUPPORTED = {
    # Formato Biossays E6
    ("OUL", "R22"): "Resultado de exame (Biossays E6)",
    ("OML", "O33"): "Pedido de exame (Biossays E6)",
    ("TSREQ", ""):  "Consulta de pedidos (query)",
    ("RSREQ", ""):  "Consulta de resultados (query)",
    # Formato HL7 genérico
    ("ORU", "R01"): "Resultado de exame (HL7 genérico)",
    ("ORM", "O01"): "Pedido de exame (HL7 genérico)",
}

# Tipos que representam RESULTADO (encaminham para process_result)
RESULT_TYPES = {("OUL", "R22"), ("ORU", "R01")}

# Tipos que representam PEDIDO DE EXAME (encaminham para process_order)
ORDER_TYPES  = {("OML", "O33"), ("ORM", "O01")}

# Tipos de CONSULTA — apenas registram, não processam dados clínicos
QUERY_TYPES  = {("TSREQ", ""), ("RSREQ", "")}


@router.post("/hl7/process", summary="Processar mensagem HL7 (uso interno)")
async def process_hl7(payload: HL7ProcessRequest, db: AsyncSession = Depends(get_db)):
    msg_key = (payload.message_type.upper(), payload.event_type.upper())

    if msg_key not in SUPPORTED:
        raise HTTPException(
            status_code=422,
            detail=f"Tipo '{payload.message_type}^{payload.event_type}' não suportado.",
        )

    if not payload.patient_id:
        raise HTTPException(
            status_code=422,
            detail="patient_id é obrigatório para processamento.",
        )

    logger.info(
        f"[{payload.control_id}] Processando {payload.message_type}^{payload.event_type} "
        f"({SUPPORTED[msg_key]}) — paciente: {payload.patient_id}"
    )

    # --- Pedidos de exame: OML^O33 (Biossays E6) ou ORM^O01 (HL7 genérico) ---
    if msg_key in ORDER_TYPES:
        exam = await process_order(
            db=db,
            control_id=payload.control_id,
            patient_id=payload.patient_id,
            parsed_data=payload.parsed_data,
        )
        await db.commit()
        return {
            "status":     "ok",
            "type":       "exam_order",
            "exam_id":    str(exam.id),
            "control_id": payload.control_id,
            "source":     f"{payload.message_type}^{payload.event_type}",
        }

    # --- Resultados de exame: OUL^R22 (Biossays E6) ou ORU^R01 (HL7 genérico) ---
    if msg_key in RESULT_TYPES:
        result = await process_result(
            db=db,
            control_id=payload.control_id,
            patient_id=payload.patient_id,
            parsed_data=payload.parsed_data,
            ml_enabled=settings.ML_ENABLED,
        )
        await db.commit()

        # Acionar ML se habilitado e resultado foi criado agora
        if settings.ML_ENABLED and result.ml_status == MLStatus.PENDING:
            ml_status, ml_result = await send_to_ml(
                control_id=payload.control_id,
                patient_id=payload.patient_id,
                exam_type_code=result.exam_type_code or "",
                exam_type_description=result.exam_type_description or "",
                observation_value=result.observation_value,
                result_id=str(result.id),
            )
            result.ml_status = ml_status
            result.ml_result = ml_result
            await db.commit()

        return {
            "status":     "ok",
            "type":       "exam_result",
            "result_id":  str(result.id),
            "control_id": payload.control_id,
            "ml_status":  result.ml_status.value,
            "source":     f"{payload.message_type}^{payload.event_type}",
        }

    # --- Mensagens de consulta: TSREQ / RSREQ ---
    if msg_key in QUERY_TYPES:
        # Apenas registra a consulta — resposta futura via protocolo dedicado
        logger.info(
            f"[{payload.control_id}] Consulta {payload.message_type} recebida "
            f"— sample_id: {payload.parsed_data.get('sample_id', '?')}"
        )
        return {
            "status":     "ok",
            "type":       "query",
            "query_type": payload.message_type,
            "control_id": payload.control_id,
            "note":       "Consulta registrada. Resposta automática em desenvolvimento.",
        }
