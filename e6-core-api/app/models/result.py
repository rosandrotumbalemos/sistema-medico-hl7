"""
models/result.py — Tabela de resultados de exame

Armazena os laudos e resultados recebidos via ORU^R01.
Também guarda o status do processamento pelo módulo de ML.
"""

import uuid
import enum
from datetime import datetime

from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.database import Base


class MLStatus(str, enum.Enum):
    PENDING    = "pending"     # Aguardando ser enviado ao ML
    PROCESSING = "processing"  # ML está processando
    COMPLETED  = "completed"   # ML concluiu com sucesso
    FAILED     = "failed"      # ML falhou ou não está disponível
    DISABLED   = "disabled"    # ML desativado no ambiente atual


class Result(Base):
    __tablename__ = "results"

    id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Identificador único da mensagem ORU^R01 (MSH-10)
    control_id = Column(String(50), unique=True, nullable=False, index=True)

    # Relacionamento com o paciente
    patient_id = Column(UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False, index=True)
    patient    = relationship("Patient", back_populates="results")

    # Dados do resultado
    order_id              = Column(String(100), nullable=True)
    exam_type_code        = Column(String(50),  nullable=True)
    exam_type_description = Column(String(200), nullable=True)

    # O conteúdo do laudo (texto completo)
    observation_value  = Column(Text,       nullable=True)
    observation_status = Column(String(10), nullable=True)

    # Status do resultado clínico: F=Final, P=Preliminar, C=Correção
    result_status       = Column(String(10), nullable=True)
    result_status_label = Column(String(50), nullable=True)

    # Data/hora em que o exame foi realizado
    observation_datetime = Column(DateTime, nullable=True)

    # Unidade que enviou o resultado
    sending_facility = Column(String(100), nullable=True)

    # Módulo de ML
    ml_status = Column(SAEnum(MLStatus), default=MLStatus.PENDING, nullable=False)
    ml_result = Column(JSONB, nullable=True)

    # ── Área médica — laudo e assinatura ──────────────────────────────────
    # Laudo escrito manualmente pelo médico (complementa o observation_value)
    doctor_notes = Column(Text, nullable=True)

    # Assinatura digital do médico responsável
    is_signed  = Column(String(1),   default="N", nullable=False)   # S = Assinado, N = Pendente
    signed_by  = Column(String(100), nullable=True)   # username do médico
    signed_at  = Column(DateTime,    nullable=True)   # data/hora da assinatura

    # Indica se o resultado foi criado manualmente (sem vir de HL7)
    is_manual  = Column(String(1), default="N", nullable=False)   # S = Manual, N = Via HL7

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Result {self.control_id!r} status={self.result_status} ml={self.ml_status}>"
