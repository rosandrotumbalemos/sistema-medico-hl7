"""
enhancer_service.py — Serviço de realce de raio-X

Carrega o XRayEnhancer e aplica sobre a imagem.
Também funciona em modo DEMO sem pesos treinados.
"""

import logging
from pathlib import Path

import torch
import numpy as np

from app.models.enhancer import XRayEnhancer
from app.services.preprocessor import tensor_to_base64

logger = logging.getLogger(__name__)

WEIGHTS_PATH = Path("weights/enhancer_xray.pt")
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


class EnhancerService:
    """Gerencia o modelo de realce de imagem."""

    def __init__(self):
        self.model = XRayEnhancer(in_channels=1, base_features=32).to(DEVICE)
        self.model.eval()
        self._demo_mode = True

        if WEIGHTS_PATH.exists():
            try:
                state = torch.load(WEIGHTS_PATH, map_location=DEVICE)
                self.model.load_state_dict(state)
                self._demo_mode = False
                logger.info("✅ Enhancer: pesos carregados de %s", WEIGHTS_PATH)
            except Exception as e:
                logger.warning("⚠️  Enhancer: falha ao carregar pesos — modo DEMO. Erro: %s", e)
        else:
            logger.info("ℹ️  Enhancer: pesos não encontrados — modo DEMO ativo.")

    @property
    def demo_mode(self) -> bool:
        return self._demo_mode

    @torch.no_grad()
    def enhance(self, tensor: torch.Tensor) -> dict:
        """
        Realça a imagem de raio-X.

        Args:
            tensor: shape (1, 1, 512, 512)

        Returns:
            dict com:
                enhanced_b64  : imagem realçada em base64 (PNG)
                contrast_gain : ganho de contraste calculado [0-inf]
                snr_gain      : melhoria de relação sinal/ruído (estimada)
                demo_mode     : True se sem pesos treinados
        """
        tensor = tensor.to(DEVICE)

        if self._demo_mode:
            enhanced = self._demo_enhance(tensor)
        else:
            enhanced = self.model(tensor)

        # Métricas de qualidade
        contrast_gain = self._compute_contrast_gain(tensor, enhanced)
        snr_gain      = self._estimate_snr_gain(tensor, enhanced)

        return {
            "enhanced_b64": tensor_to_base64(enhanced),
            "contrast_gain": round(contrast_gain, 4),
            "snr_gain":      round(snr_gain, 4),
            "demo_mode":     self._demo_mode,
        }

    def _demo_enhance(self, tensor: torch.Tensor) -> torch.Tensor:
        """
        Realce demo: aplica CLAHE simulado via operações de tensor.
        Aumenta contraste local sem modelo treinado.
        """
        x = tensor.clone()

        # Normalização por percentil (stretch de histograma)
        flat = x.view(-1)
        p2  = float(flat.kthvalue(max(1, int(len(flat) * 0.02))).values)
        p98 = float(flat.kthvalue(min(len(flat), int(len(flat) * 0.98))).values)
        if p98 > p2:
            x = (x - p2) / (p98 - p2)

        # Gamma correction suave para realce de médias tonalidades
        x = torch.pow(x.clamp(0.01, 1.0), 0.75)

        # Sharpen leve com unsharp mask
        import torch.nn.functional as F
        blur = F.avg_pool2d(x, kernel_size=5, stride=1, padding=2)
        x = x + 0.3 * (x - blur)

        return x.clamp(0.0, 1.0)

    def _compute_contrast_gain(self, original: torch.Tensor, enhanced: torch.Tensor) -> float:
        """Razão de contraste (desvio padrão) entre realçada e original."""
        std_orig = float(original.std().item())
        std_enh  = float(enhanced.std().item())
        if std_orig < 1e-6:
            return 1.0
        return std_enh / std_orig

    def _estimate_snr_gain(self, original: torch.Tensor, enhanced: torch.Tensor) -> float:
        """Estimativa simplificada de ganho SNR."""
        signal_orig = float(original.mean().item())
        noise_orig  = float(original.std().item())
        signal_enh  = float(enhanced.mean().item())
        noise_enh   = float(enhanced.std().item())

        snr_orig = signal_orig / (noise_orig + 1e-6)
        snr_enh  = signal_enh  / (noise_enh  + 1e-6)

        if snr_orig < 1e-6:
            return 1.0
        return snr_enh / snr_orig


# Instância global
enhancer_service = EnhancerService()
