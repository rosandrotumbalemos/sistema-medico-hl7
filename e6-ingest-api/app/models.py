"""
models.py — Modelo da tabela de mensagens HL7

Define como as mensagens HL7 serão armazenadas no banco de dados.
Cada linha da tabela representa uma mensagem recebida do RIS/PACS.
"""

import uuid
import enum
from datetime import datetime

from sqlalchemy import Column, String, Text, DateTime, Integer, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.database import Base


class MessageStatus(str, enum.Enum):
    """
    Ciclo de vida de uma mensagem:
    - received      → chegou e foi salva no banco
    - forwarded     → foi repassada com sucesso para a Core API
    - forward_failed → não foi possível repassar (Core API indisponível, etc.)
    """
    RECEIVED = "received"
    FORWARDED = "forwarded"
    FORWARD_FAILED = "forward_failed"


class HL7Message(Base):
    """
    Tabela: hl7_messages

    Armazena cada mensagem HL7 recebida com seus campos extraídos
    e o conteúdo bruto original, para rastreabilidade completa.
    """
    __tablename__ = "hl7_messages"

    # Identificador único interno (gerado automaticamente)
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Identificador da mensagem vindo do próprio equipamento (MSH-10)
    # Deve ser único para detectar mensagens duplicadas
    control_id = Column(String(50), unique=True, nullable=False, index=True)

    # Tipo da mensagem: ORU (resultado) ou ORM (pedido)
    message_type = Column(String(10), nullable=False, index=True)

    # Evento: R01 (resultado de exame), O01 (pedido de exame)
    event_type = Column(String(10), nullable=False)

    # Dados do paciente extraídos do segmento PID
    patient_id = Column(String(100), nullable=True, index=True)
    patient_name = Column(String(200), nullable=True)

    # Sistema e unidade que enviou a mensagem (do equipamento)
    sending_application = Column(String(100), nullable=True)
    sending_facility = Column(String(100), nullable=True)

    # Data/hora da mensagem conforme informado pelo equipamento
    message_datetime = Column(DateTime, nullable=True)

    # Mensagem HL7 original, guardada integralmente para auditoria
    raw_hl7 = Column(Text, nullable=False)

    # Campos extraídos e organizados em JSON (varia por tipo de mensagem)
    parsed_data = Column(JSONB, nullable=True)

    # Status atual no fluxo de processamento
    status = Column(
        SAEnum(MessageStatus),
        default=MessageStatus.RECEIVED,
        nullable=False,
        index=True,
    )

    # Quantas vezes tentamos repassar para a Core API
    forward_attempts = Column(Integer, default=0, nullable=False)

    # Controle de tempo
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return (
            f"<HL7Message control_id={self.control_id!r} "
            f"type={self.message_type}^{self.event_type} "
            f"patient={self.patient_id!r} status={self.status}>"
        )
