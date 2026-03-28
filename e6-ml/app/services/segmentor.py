"""
segmentor.py — Serviço de segmentação de pulmões

Carrega o modelo U-Net e aplica sobre a imagem de raio-X.
Se não houver pesos treinados (arquivo .pt), opera em modo DEMO:
  - Gera uma máscara sintética realista para fins de demonstração.
  - Perfeito para testar o pipeline sem precisar treinar o modelo.
"""

import os
import logging
from pathlib import Path

import numpy as np
import torch

from app.models.unet import UNet
from app.services.preprocessor import tensor_to_base64

logger = logging.getLogger(__name__)

WEIGHTS_PATH = Path("weights/unet_lungs.pt")
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


class LungSegmentor:
    """Gerencia o modelo U-Net de segmentação."""

    def __init__(self):
        self.model = UNet(in_channels=1, out_channels=1, features=64).to(DEVICE)
        self.model.eval()
        self._demo_mode = True

        if WEIGHTS_PATH.exists():
            try:
                state = torch.load(WEIGHTS_PATH, map_location=DEVICE)
                self.model.load_state_dict(state)
                self._demo_mode = False
                logger.info("✅ Segmentador: pesos carregados de %s", WEIGHTS_PATH)
            except Exception as e:
                logger.warning("⚠️  Segmentador: falha ao carregar pesos — modo DEMO ativo. Erro: %s", e)
        else:
            logger.info("ℹ️  Segmentador: pesos não encontrados — modo DEMO ativo.")

    @property
    def demo_mode(self) -> bool:
        return self._demo_mode

    @torch.no_grad()
    def segment(self, tensor: torch.Tensor) -> dict:
        """
        Aplica segmentação sobre o tensor de entrada.

        Args:
            tensor: shape (1, 1, 512, 512)

        Returns:
            dict com:
                mask_b64    : imagem PNG da máscara em base64
                overlay_b64 : raio-X com máscara sobreposta em base64
                lung_area_pct: porcentagem da imagem ocupada pelos pulmões
                confidence  : confiança média do modelo [0-1]
                demo_mode   : True se sem pesos treinados
        """
        tensor = tensor.to(DEVICE)

        if self._demo_mode:
            mask = self._demo_mask(tensor)
        else:
            mask = self.model(tensor)

        # Binariza com threshold 0.5
        binary_mask = (mask > 0.5).float()

        # Calcula métricas
        lung_area_pct = float(binary_mask.mean().item() * 100)
        confidence    = float(mask[binary_mask > 0].mean().item()) if binary_mask.sum() > 0 else 0.0

        # Gera overlay: raio-X original com máscara semitransparente
        overlay = self._create_overlay(tensor, mask)

        return {
            "mask_b64":     tensor_to_base64(binary_mask),
            "overlay_b64":  tensor_to_base64(overlay),
            "lung_area_pct": round(lung_area_pct, 2),
            "confidence":   round(confidence, 4),
            "demo_mode":    self._demo_mode,
        }

    def _demo_mask(self, tensor: torch.Tensor) -> torch.Tensor:
        """
        Gera máscara sintética realista para modo demo.
        Cria duas elipses (pulmão esquerdo e direito) com bordas suavizadas.
        """
        _, _, H, W = tensor.shape
        mask = torch.zeros(1, 1, H, W)

        cy, cx = H // 2 + H // 16, W // 2
        ry, rx = H // 3, W // 5

        y_grid, x_grid = torch.meshgrid(
            torch.arange(H, dtype=torch.float32),
            torch.arange(W, dtype=torch.float32),
            indexing="ij",
        )

        # Pulmão esquerdo
        offset = W // 6
        dist_l = ((x_grid - (cx - offset)) / rx) ** 2 + ((y_grid - cy) / ry) ** 2
        mask[0, 0] += torch.exp(-dist_l * 2.5).clamp(0, 1)

        # Pulmão direito
        dist_r = ((x_grid - (cx + offset)) / rx) ** 2 + ((y_grid - cy) / ry) ** 2
        mask[0, 0] += torch.exp(-dist_r * 2.5).clamp(0, 1)

        return mask.clamp(0, 1).to(tensor.device)

    def _create_overlay(self, image: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
        """Mistura raio-X com máscara para visualização."""
        alpha = 0.35
        # Máscara em vermelho (no contexto cinza: clareia as regiões)
        overlay = image.clone()
        overlay = overlay + alpha * mask * (1.0 - image)
        return overlay.clamp(0, 1)


# Instância global (carregada uma vez ao iniciar o servidor)
segmentor = LungSegmentor()
