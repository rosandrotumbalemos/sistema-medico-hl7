"""
schemas.py — Formatos de entrada e saída da API

Define exatamente o que a API espera receber e o que ela devolve.
O FastAPI usa esses modelos para validar automaticamente os dados
e gerar a documentação interativa em /docs.
"""

import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel

from app.models import MessageStatus


# ---------------------------------------------------------------------------
# Entrada: payload enviado pelo Listener HL7
# ---------------------------------------------------------------------------

class HL7IngestRequest(BaseModel):
    """
    Dados enviados pelo Listener após receber uma mensagem do equipamento.
    O campo 'raw' contém a mensagem HL7 completa e intacta.
    """
    raw: str             # Mensagem HL7 bruta (texto completo)
    msg_type: str        # Tipo: ORU, ORM, ADT
    event: str           # Evento: R01, O01, A01
    control_id: str      # ID único da mensagem (vem do equipamento)
    patient_id: Optional[str] = None  # ID do paciente (se o Listener já extraiu)

    class Config:
        json_schema_extra = {
            "example": {
                "raw": "MSH|^~\\&|RIS|HOSPITAL|E6|INGEST|20240101120000||ORU^R01|MSG001|P|2.5",
                "msg_type": "ORU",
                "event": "R01",
                "control_id": "MSG001",
                "patient_id": "12345",
            }
        }


# ---------------------------------------------------------------------------
# Saída: resposta após processar a mensagem
# ---------------------------------------------------------------------------

class HL7IngestResponse(BaseModel):
    """
    Resposta retornada ao Listener após processar a mensagem.
    Confirma que foi salva e informa se foi repassada para a Core API.
    """
    id: str                  # ID interno gerado para esta mensagem
    control_id: str          # Mesmo ID que veio na requisição
    message_type: str        # ORU ou ORM
    event_type: str          # R01 ou O01
    status: MessageStatus    # Estado atual: received, forwarded ou forward_failed
    forwarded: bool          # True se foi repassado para a Core API
    message: str             # Mensagem legível explicando o resultado


# ---------------------------------------------------------------------------
# Saída: listagem e consulta de mensagens salvas
# ---------------------------------------------------------------------------

class HL7MessageOut(BaseModel):
    """
    Representação completa de uma mensagem salva, usada nas rotas de consulta.
    """
    id: uuid.UUID
    control_id: str
    message_type: str
    event_type: str
    patient_id: Optional[str] = None
    patient_name: Optional[str] = None
    sending_application: Optional[str] = None
    sending_facility: Optional[str] = None
    message_datetime: Optional[datetime] = None
    status: MessageStatus
    forward_attempts: int
    parsed_data: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True  # Permite criar a partir de objetos SQLAlchemy
