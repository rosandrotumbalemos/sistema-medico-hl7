"""
ml.py — Rotas da API de Machine Learning

Dois endpoints principais:

  POST /ml/process  — Chamado automaticamente pela Core API quando chega
                      um novo resultado de exame. Recebe a imagem em base64
                      (ou gera uma imagem demo se não vier imagem do PACS).

  POST /ml/analyze  — Chamado diretamente (ex: pelo frontend ou por um
                      técnico) para analisar uma imagem avulsa.

  GET  /ml/status   — Informa se os modelos estão em modo DEMO ou com
                      pesos reais carregados.
"""

import logging
from typing import Optional

import torch
from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel

from app.services.preprocessor    import base64_to_tensor, bytes_to_tensor
from app.services.segmentor       import segmentor
from app.services.enhancer_service import enhancer_service

router = APIRouter()
logger = logging.getLogger(__name__)


# ── Schemas de entrada/saída ──────────────────────────────────────────────

class ProcessRequest(BaseModel):
    """
    Recebido da Core API.
    image_b64 é opcional: se não vier (ex: HL7 sem imagem do PACS),
    o módulo gera uma imagem demo sintética para manter o pipeline funcionando.
    """
    result_id:  str
    patient_id: str
    exam_type:  str
    image_b64:  Optional[str] = None   # None → usa raio-X sintético demo


class ProcessResponse(BaseModel):
    result_id:    str
    status:       str            # "ok" | "error"
    segmentation: Optional[dict] = None
    enhancement:  Optional[dict] = None
    used_demo_image: bool = False
    error:        Optional[str]  = None


class AnalyzeResponse(BaseModel):
    status:       str
    segmentation: Optional[dict] = None
    enhancement:  Optional[dict] = None
    error:        Optional[str]  = None


# ── Helpers ───────────────────────────────────────────────────────────────

def _generate_demo_xray() -> torch.Tensor:
    """
    Gera um raio-X sintético (512x512) para demonstração.
    Simula a aparência geral de um raio-X de tórax:
      - Fundo escuro (ar)
      - Região central clara (mediastino/coluna)
      - Campos laterais semi-claros (pulmões)
      - Gradiente inferior (diafragma)
    """
    H, W = 512, 512
    y = torch.linspace(0, 1, H).unsqueeze(1).expand(H, W)
    x = torch.linspace(0, 1, W).unsqueeze(0).expand(H, W)

    # Base escura
    img = torch.full((H, W), 0.05)

    # Gradiente geral de cima para baixo
    img = img + y * 0.15

    # Região central (mediastino)
    cx = 0.5
    dist_center = ((x - cx) / 0.08) ** 2
    img = img + 0.35 * torch.exp(-dist_center)

    # Campo pulmonar esquerdo
    dist_l = ((x - 0.3) / 0.14) ** 2 + ((y - 0.45) / 0.22) ** 2
    img = img + 0.18 * torch.exp(-dist_l)

    # Campo pulmonar direito
    dist_r = ((x - 0.7) / 0.14) ** 2 + ((y - 0.45) / 0.22) ** 2
    img = img + 0.18 * torch.exp(-dist_r)

    # Diafragma (região inferior mais clara)
    img = img + 0.25 * torch.exp(-((y - 0.78) / 0.06) ** 2)

    # Ruído leve para realismo
    noise = torch.randn(H, W) * 0.015
    img = (img + noise).clamp(0.0, 1.0)

    return img.unsqueeze(0).unsqueeze(0)  # (1, 1, 512, 512)


# ── Endpoints ─────────────────────────────────────────────────────────────

@router.post("/process", response_model=ProcessResponse)
async def process_result(body: ProcessRequest):
    """
    Processa automaticamente a imagem de um resultado de exame.
    Chamado pela Core API após receber ORU^R01.
    """
    used_demo = False
    logger.info(
        "ML process — result_id=%s patient=%s exam=%s image=%s",
        body.result_id, body.patient_id, body.exam_type,
        "fornecida" if body.image_b64 else "demo sintético",
    )

    try:
        if body.image_b64:
            tensor, _ = base64_to_tensor(body.image_b64)
        else:
            tensor = _generate_demo_xray()
            used_demo = True
            logger.info(
                "result_id=%s — sem imagem do PACS, usando raio-X demo.",
                body.result_id,
            )

        seg_result = segmentor.segment(tensor)
        enh_result = enhancer_service.enhance(tensor)

        return ProcessResponse(
            result_id=body.result_id,
            status="ok",
            segmentation=seg_result,
            enhancement=enh_result,
            used_demo_image=used_demo,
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
        tensor, _ = bytes_to_tensor(image_bytes)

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
    import os
    from pathlib import Path
    return {
        "segmentor": {
            "model":     "UNet — Lung Segmentation",
            "demo_mode": segmentor.demo_mode,
            "weights":   "weights/unet_lungs.pt",
            "loaded":    Path("weights/unet_lungs.pt").exists(),
        },
        "enhancer": {
            "model":     "XRayEnhancer",
            "demo_mode": enhancer_service.demo_mode,
            "weights":   "weights/enhancer_xray.pt",
            "loaded":    Path("weights/enhancer_xray.pt").exists(),
        },
        "device": "cuda" if torch.cuda.is_available() else "cpu",
    }
