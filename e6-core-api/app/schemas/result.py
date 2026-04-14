import uuid
from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel
from app.models.result import MLStatus


class ResultOut(BaseModel):
    id: uuid.UUID
    control_id: str
    patient_id: uuid.UUID
    order_id: Optional[str] = None
    exam_type_code: Optional[str] = None
    exam_type_description: Optional[str] = None
    observation_value: Optional[str] = None
    result_status_label: Optional[str] = None
    observation_datetime: Optional[datetime] = None
    sending_facility: Optional[str] = None
    ml_status: MLStatus
    ml_result: Optional[Dict[str, Any]] = None
    # Campos da área médica
    doctor_notes: Optional[str] = None
    is_signed: str = "N"
    signed_by: Optional[str] = None
    signed_at: Optional[datetime] = None
    is_manual: str = "N"
    created_at: datetime

    class Config:
        from_attributes = True


class ResultUpdate(BaseModel):
    """Edição de resultado existente pelo médico."""
    doctor_notes: Optional[str] = None
    observation_value: Optional[str] = None
    exam_type_description: Optional[str] = None


class ResultCreate(BaseModel):
    """Criação de resultado manual (sem vir de HL7)."""
    patient_id: str                         # patient_id do paciente (campo único na tabela patients)
    exam_type_code: str
    exam_type_description: str
    observation_value: Optional[str] = None
    doctor_notes: Optional[str] = None
    result_status_label: Optional[str] = "Manual"
