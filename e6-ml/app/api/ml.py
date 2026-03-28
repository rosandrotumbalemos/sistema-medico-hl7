"""
ml.py — Rotas da API de Machine Learning

Dois endpoints principais:

  POST /ml/process  — Chamado automaticamente pela Core API quando chega
                      um novo resultado de exame. Recebe a imagem em base64.

  POST /ml/analyze  — Chamado diretamente (ex: pelo frontend ou por um
                      técnico) para analisar uma imagem avulsa.

  GET  /ml/status   — Informa se os modelos estão em modo DEMO ou com
                      pesos reais carregados.
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel

from app.services.preprocessor  import base64_to_tensor, bytes_to_tensor
from app.services.segmentor      import segmentor
from app.services.enhancer_service import enhancer_service

router  = APIRouter()
logger  = logging.getLogger(__name__)


# ── Schemas de entrada/saída ──────────────────────────────────────────────

class ProcessRequest(BaseModel):
    """Recebido da Core API — imagem em base64."""
    result_id:   str
    patient_id:  str
    exam_type:   str
    image_b64:   str             # PNG ou JPEG em base64


class ProcessResponse(BaseModel):
    result_id:    str
    status:       str            # "ok" | "error"
    segmentation: Optional[dict] = None
    enhancement:  Optional[dict] = None
    error:        Optional[str]  = None


class AnalyzeResponse(BaseModel):
    status:       str
    segmentation: Optional[dict] = None
    enhancement:  Optional[dict] = None
    error:        Optional[str]  = None


# ── Endpoints ─────────────────────────────────────────────────────────────

@router.post("/process", response_model=ProcessResponse)
async def process_result(body: ProcessRequest):
    """
    Processa automaticamente a imagem de um resultado de exame.
    Chamado pela Core API após receber ORU^R01.
    """
    logger.info("ML process — result_id=%s patient=%s exam=%s",
                body.result_id, body.patient_id, body.exam_type)
    try:
        tensor, orig_size = base64_to_tensor(body.image_b64)

        seg_result = segmentor.segment(tensor)
        enh_result = enhancer_service.enhance(tensor)

        return ProcessResponse(
            result_id=body.result_id,
            status="ok",
            segmentation=seg_result,
            enhancement=enh_result,
        )
    except Exception as exc:
        logger.exception("Erro no processamento ML: %s", exc)
        return ProcessResponse(
            result_id=body.result_id,
            status="error",
            error=str(exc),
        )


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_image(file: UploadFile = File(...)):
    """
    Analisa uma imagem enviada diretamente (upload).
    Útil para testes e análise manual via frontend.
    """
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Arquivo deve ser uma imagem (PNG, JPEG).")

    logger.info("ML analyze — arquivo=%s tipo=%s", file.filename, file.content_type)

    try:
        image_bytes = await file.read()
        tensor, orig_size = bytes_to_tensor(image_bytes)

        seg_result = segmentor.segment(tensor)
        enh_result = enhancer_service.enhance(tensor)

        return AnalyzeResponse(
            status="ok",
            segmentation=seg_result,
            enhancement=enh_result,
        )
    except Exception as exc:
        logger.exception("Erro ao analisar imagem: %s", exc)
        return AnalyzeResponse(status="error", error=str(exc))


@router.get("/status")
async def ml_status():
    """Retorna o estado dos modelos (demo ou pesos reais)."""
    return {
        "segmentor": {
            "model":     "UNet — Lung Segmentation",
            "demo_mode": segmentor.demo_mode,
            "device":    str(segmentor.model.parameters().__next__().device)
                         if not segmentor.demo_mode else "cpu",
        },
        "enhancer": {
            "model":     "XRayEnhancer",
            "demo_mode": enhancer_service.demo_mode,
        },
    }
