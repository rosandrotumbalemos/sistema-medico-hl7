"""
routes.py — Rotas (endpoints) da E6 Ingest API

Define os endereços HTTP que a API disponibiliza:
  POST /api/v1/hl7/ingest        → Recebe e processa mensagem HL7
  GET  /api/v1/hl7/messages      → Lista mensagens salvas
  GET  /api/v1/hl7/messages/{id} → Consulta uma mensagem pelo control_id
  GET  /api/v1/health            → Verifica se a API está no ar
"""

import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.forwarder import forward_to_core_api
from app.models import HL7Message, MessageStatus
from app.parser import parse_hl7_message
from app.schemas import HL7IngestRequest, HL7IngestResponse, HL7MessageOut

logger = logging.getLogger(__name__)
router = APIRouter()

# Tipos de mensagem aceitos pelo sistema
# Inclui os tipos padrão HL7 genérico e os tipos específicos do Biossays E6
SUPPORTED_MESSAGES: dict[tuple[str, str], str] = {
    # Formato Biossays E6 (conforme manual de interface)
    ("OUL", "R22"): "Resultado de exame (Biossays E6)",
    ("OML", "O33"): "Pedido de exame (Biossays E6)",
    ("TSREQ", ""):  "Consulta de pedidos (Biossays E6)",
    ("RSREQ", ""):  "Consulta de resultados (Biossays E6)",
    # Formato HL7 genérico (RIS/PACS de imagem e outros)
    ("ORU", "R01"): "Resultado de exame (HL7 genérico)",
    ("ORM", "O01"): "Pedido de exame (HL7 genérico)",
}


# ---------------------------------------------------------------------------
# POST /hl7/ingest — Ponto de entrada principal
# ---------------------------------------------------------------------------

@router.post(
    "/hl7/ingest",
    response_model=HL7IngestResponse,
    summary="Receber mensagem HL7",
    description="Recebe uma mensagem HL7 do Listener, salva no banco e repassa para a Core API.",
)
async def ingest_hl7(
    payload: HL7IngestRequest,
    db: AsyncSession = Depends(get_db),
):
    msg_key = (payload.msg_type.upper(), payload.event.upper())

    # 1. Verificar se o tipo de mensagem é suportado
    if msg_key not in SUPPORTED_MESSAGES:
        logger.warning(
            f"Tipo de mensagem não suportado recebido: {payload.msg_type}^{payload.event} "
            f"(control_id={payload.control_id})"
        )
        raise HTTPException(
            status_code=422,
            detail=(
                f"Tipo de mensagem '{payload.msg_type}^{payload.event}' não é suportado. "
                f"Tipos aceitos: {', '.join(f'{m}^{e}' for m, e in SUPPORTED_MESSAGES)}"
            ),
        )

    # 2. Verificar se essa mensagem já foi recebida antes (evitar duplicatas)
    existing_result = await db.execute(
        select(HL7Message).where(HL7Message.control_id == payload.control_id)
    )
    if existing_result.scalar_one_or_none():
        logger.warning(f"Mensagem duplicada ignorada: control_id={payload.control_id}")
        raise HTTPException(
            status_code=409,
            detail=f"Mensagem com control_id '{payload.control_id}' já foi processada anteriormente.",
        )

    # 3. Interpretar os campos da mensagem HL7
    logger.info(
        f"[{payload.control_id}] Processando {payload.msg_type}^{payload.event} "
        f"({SUPPORTED_MESSAGES[msg_key]})"
    )
    parsed = parse_hl7_message(payload.raw)

    # 4. Salvar no banco de dados
    message = HL7Message(
        control_id=payload.control_id,
        message_type=payload.msg_type.upper(),
        event_type=payload.event.upper(),
        patient_id=parsed.get("patient_id") or payload.patient_id,
        patient_name=parsed.get("patient_name"),
        sending_application=parsed.get("sending_application"),
        sending_facility=parsed.get("sending_facility"),
        message_datetime=parsed.get("message_datetime"),
        raw_hl7=payload.raw,
        parsed_data=parsed.get("details", {}),
        status=MessageStatus.RECEIVED,
        forward_attempts=0,
    )

    db.add(message)
    await db.commit()
    await db.refresh(message)

    logger.info(
        f"[{payload.control_id}] Salvo no banco — "
        f"paciente: {message.patient_id or 'não identificado'} | "
        f"unidade: {message.sending_facility or 'não informada'}"
    )

    # 5. Repassar para a Core API
    forwarded = await forward_to_core_api(
        control_id=message.control_id,
        message_type=message.message_type,
        event_type=message.event_type,
        patient_id=message.patient_id,
        parsed_data=message.parsed_data or {},
        raw_hl7=payload.raw,
    )

    # 6. Atualizar status no banco conforme resultado do repasse
    message.status = MessageStatus.FORWARDED if forwarded else MessageStatus.FORWARD_FAILED
    message.forward_attempts = 1
    message.updated_at = datetime.utcnow()
    await db.commit()

    result_msg = (
        "Mensagem recebida, salva e repassada com sucesso."
        if forwarded
        else "Mensagem salva no banco, mas não foi possível repassar para a Core API no momento."
    )

    logger.info(f"[{payload.control_id}] Concluído — status: {message.status.value}")

    return HL7IngestResponse(
        id=str(message.id),
        control_id=message.control_id,
        message_type=message.message_type,
        event_type=message.event_type,
        status=message.status,
        forwarded=forwarded,
        message=result_msg,
    )


# ---------------------------------------------------------------------------
# GET /hl7/messages — Listar mensagens salvas
# ---------------------------------------------------------------------------

@router.get(
    "/hl7/messages",
    response_model=list[HL7MessageOut],
    summary="Listar mensagens HL7",
    description="Retorna as mensagens recebidas, com filtros opcionais por paciente e status.",
)
async def list_messages(
    limit: int = Query(default=50, ge=1, le=500, description="Máximo de registros a retornar"),
    offset: int = Query(default=0, ge=0, description="A partir de qual registro começar"),
    patient_id: Optional[str] = Query(default=None, description="Filtrar por ID do paciente"),
    status: Optional[MessageStatus] = Query(default=None, description="Filtrar por status"),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(HL7Message)
        .order_by(HL7Message.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    if patient_id:
        query = query.where(HL7Message.patient_id == patient_id)
    if status:
        query = query.where(HL7Message.status == status)

    result = await db.execute(query)
    return result.scalars().all()


# ---------------------------------------------------------------------------
# GET /hl7/messages/{control_id} — Consultar mensagem específica
# ---------------------------------------------------------------------------

@router.get(
    "/hl7/messages/{control_id}",
    response_model=HL7MessageOut,
    summary="Consultar mensagem por control_id",
    description="Retorna os detalhes completos de uma mensagem pelo seu identificador único.",
)
async def get_message(control_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(HL7Message).where(HL7Message.control_id == control_id)
    )
    msg = result.scalar_one_or_none()
    if not msg:
        raise HTTPException(
            status_code=404,
            detail=f"Mensagem com control_id '{control_id}' não encontrada.",
        )
    return msg


# ---------------------------------------------------------------------------
# GET /health — Verificação de saúde
# ---------------------------------------------------------------------------

@router.get(
    "/health",
    summary="Health check",
    description="Confirma que a API está no ar e funcionando.",
)
async def health_check():
    return {
        "status": "ok",
        "service": "e6-ingest-api",
        "version": "1.0.0",
    }
