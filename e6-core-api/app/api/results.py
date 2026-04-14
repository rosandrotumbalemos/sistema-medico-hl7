"""
api/results.py — Rotas de resultados de exame

GET    /results                  → lista resultados (todos autenticados)
GET    /results/{control_id}     → detalhes de um resultado
PATCH  /results/{control_id}     → edita laudo (médicos e admin)
POST   /results/manual           → cria resultado manual (médicos e admin)
POST   /results/{control_id}/sign → assina o laudo (médicos e admin)
"""

import uuid
import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_doctor_or_admin
from app.database import get_db
from app.models.patient import Patient
from app.models.result import MLStatus, Result
from app.models.user import User
from app.schemas.result import ResultCreate, ResultOut, ResultUpdate

router = APIRouter(prefix="/results", tags=["Resultados de Exame"])
logger = logging.getLogger(__name__)


# ── Listar resultados ─────────────────────────────────────────────────────────

@router.get("", response_model=list[ResultOut], summary="Listar resultados de exame")
async def list_results(
    limit:     int = Query(default=50, ge=1, le=500),
    offset:    int = Query(default=0, ge=0),
    ml_status: Optional[MLStatus] = Query(default=None),
    is_signed: Optional[str]      = Query(default=None, description="S = assinados, N = pendentes"),
    is_manual: Optional[str]      = Query(default=None, description="S = manuais, N = via HL7"),
    db:        AsyncSession = Depends(get_db),
    _:         User = Depends(get_current_user),
):
    query = select(Result).order_by(Result.created_at.desc()).limit(limit).offset(offset)
    if ml_status:
        query = query.where(Result.ml_status == ml_status)
    if is_signed is not None:
        query = query.where(Result.is_signed == is_signed)
    if is_manual is not None:
        query = query.where(Result.is_manual == is_manual)

    result = await db.execute(query)
    return result.scalars().all()


# ── Detalhe de resultado ──────────────────────────────────────────────────────

@router.get("/{control_id}", response_model=ResultOut, summary="Detalhes do resultado")
async def get_result(
    control_id: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    res = await _get_or_404(db, control_id)
    return res


# ── Editar laudo (médicos e admin) ────────────────────────────────────────────

@router.patch("/{control_id}", response_model=ResultOut, summary="Editar laudo médico")
async def update_result(
    control_id: str,
    body:       ResultUpdate,
    db:         AsyncSession = Depends(get_db),
    user:       User = Depends(require_doctor_or_admin),
):
    """
    Permite ao médico adicionar ou editar:
      - doctor_notes: laudo/observação médica
      - observation_value: valor do exame (se precisar corrigir)
      - exam_type_description: descrição do tipo de exame
    """
    res = await _get_or_404(db, control_id)

    if res.is_signed == "S":
        raise HTTPException(
            status_code=400,
            detail="Resultado já assinado. Para alterar, o médico deve desassinar primeiro.",
        )

    if body.doctor_notes is not None:
        res.doctor_notes = body.doctor_notes
    if body.observation_value is not None:
        res.observation_value = body.observation_value
    if body.exam_type_description is not None:
        res.exam_type_description = body.exam_type_description

    res.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(res)

    logger.info(f"[{control_id}] Laudo editado por {user.username}")
    return res


# ── Criar resultado manual (médicos e admin) ──────────────────────────────────

@router.post("/manual", response_model=ResultOut, summary="Criar resultado manual")
async def create_manual_result(
    body: ResultCreate,
    db:   AsyncSession = Depends(get_db),
    user: User = Depends(require_doctor_or_admin),
):
    """
    Cria um resultado de exame manualmente, sem vir de mensagem HL7.
    Útil para laudos retroativos ou exames realizados fora do sistema.
    """
    # Busca o paciente pelo patient_id (campo único na tabela patients)
    pat_result = await db.execute(
        select(Patient).where(Patient.patient_id == body.patient_id)
    )
    patient = pat_result.scalar_one_or_none()
    if not patient:
        raise HTTPException(
            status_code=404,
            detail=f"Paciente '{body.patient_id}' não encontrado.",
        )

    # Gera control_id único para resultado manual
    control_id = f"MANUAL-{uuid.uuid4().hex[:10].upper()}"

    result = Result(
        control_id=control_id,
        patient_id=patient.id,
        exam_type_code=body.exam_type_code,
        exam_type_description=body.exam_type_description,
        observation_value=body.observation_value,
        doctor_notes=body.doctor_notes,
        result_status_label=body.result_status_label or "Manual",
        ml_status=MLStatus.DISABLED,
        is_manual="S",
        is_signed="N",
    )

    db.add(result)
    await db.commit()
    await db.refresh(result)

    logger.info(f"[{control_id}] Resultado manual criado por {user.username} — paciente {body.patient_id}")
    return result


# ── Assinar laudo (médicos e admin) ───────────────────────────────────────────

@router.post("/{control_id}/sign", response_model=ResultOut, summary="Assinar laudo")
async def sign_result(
    control_id: str,
    db:   AsyncSession = Depends(get_db),
    user: User = Depends(require_doctor_or_admin),
):
    """
    Assina digitalmente o laudo, registrando quem assinou e quando.
    Após assinar, o resultado não pode ser editado sem desassinar.
    """
    res = await _get_or_404(db, control_id)

    if res.is_signed == "S":
        raise HTTPException(status_code=400, detail="Laudo já está assinado.")

    res.is_signed = "S"
    res.signed_by = user.username
    res.signed_at = datetime.utcnow()
    res.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(res)

    logger.info(f"[{control_id}] Laudo assinado por {user.username}")
    return res


# ── Desassinar laudo (somente admin) ─────────────────────────────────────────

@router.post("/{control_id}/unsign", response_model=ResultOut, summary="Cancelar assinatura")
async def unsign_result(
    control_id: str,
    db:   AsyncSession = Depends(get_db),
    user: User = Depends(require_doctor_or_admin),
):
    """Remove a assinatura para permitir edição. Apenas admin pode desassinar."""
    from app.models.user import UserRole
    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=403,
            detail="Apenas administradores podem cancelar uma assinatura.",
        )

    res = await _get_or_404(db, control_id)
    res.is_signed  = "N"
    res.signed_by  = None
    res.signed_at  = None
    res.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(res)

    logger.info(f"[{control_id}] Assinatura removida por {user.username} (admin)")
    return res


# ── Helper ────────────────────────────────────────────────────────────────────

async def _get_or_404(db: AsyncSession, control_id: str) -> Result:
    result = await db.execute(select(Result).where(Result.control_id == control_id))
    res = result.scalar_one_or_none()
    if not res:
        raise HTTPException(status_code=404, detail=f"Resultado '{control_id}' não encontrado.")
    return res
