"""
preprocessor.py — Prepara a imagem antes de entrar nos modelos

Raio-X vem de diversas fontes: DICOM, JPEG, PNG, tamanhos variados.
Este módulo padroniza tudo para o formato que os modelos esperam:
  - Escala de cinza (1 canal)
  - Tamanho 512x512 pixels
  - Valores entre 0 e 1 (float32)
  - Formato tensor PyTorch: (1, 1, 512, 512)
"""

import io
import base64
import logging
from typing import Tuple

import numpy as np
import torch
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)

# Tamanho padrão que os modelos esperam
TARGET_SIZE = (512, 512)


def bytes_to_tensor(image_bytes: bytes) -> Tuple[torch.Tensor, Tuple[int, int]]:
    """
    Converte bytes de imagem (PNG/JPEG/etc.) em tensor PyTorch.

    Retorna:
        tensor  : shape (1, 1, 512, 512) — pronto para o modelo
        orig_size: (largura, altura) original — para redimensionar o resultado
    """
    img = Image.open(io.BytesIO(image_bytes))
    orig_size = img.size  # (width, height)

    # Converte para escala de cinza
    img = ImageOps.grayscale(img)

    # CLAHE manual via PIL: equalização adaptativa simples
    img = _apply_clahe(img)

    # Redimensiona para 512x512
    img = img.resize(TARGET_SIZE, Image.LANCZOS)

    # Normaliza para [0, 1]
    arr = np.array(img, dtype=np.float32) / 255.0

    # Shape: (1, 1, 512, 512)
    tensor = torch.from_numpy(arr).unsqueeze(0).unsqueeze(0)

    return tensor, orig_size


def base64_to_tensor(b64_string: str) -> Tuple[torch.Tensor, Tuple[int, int]]:
    """Converte imagem em base64 (string) em tensor."""
    # Remove prefixo data:image/...;base64, se presente
    if "," in b64_string:
        b64_string = b64_string.split(",", 1)[1]
    image_bytes = base64.b64decode(b64_string)
    return bytes_to_tensor(image_bytes)


def tensor_to_bytes(tensor: torch.Tensor, orig_size: Tuple[int, int] = None) -> bytes:
    """
    Converte tensor de saída do modelo de volta para bytes PNG.

    Aceita tensors shape: (1,1,H,W) ou (1,H,W) ou (H,W).
    """
    # Remove dimensões extras
    arr = tensor.detach().cpu().squeeze().numpy()

    # Garante float em [0,1]
    arr = np.clip(arr, 0.0, 1.0)

    # Converte para uint8
    arr_uint8 = (arr * 255).astype(np.uint8)

    img = Image.fromarray(arr_uint8, mode="L")

    # Redimensiona de volta ao tamanho original se fornecido
    if orig_size and orig_size != TARGET_SIZE:
        img = img.resize(orig_size, Image.LANCZOS)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def tensor_to_base64(tensor: torch.Tensor, orig_size: Tuple[int, int] = None) -> str:
    """Converte tensor de saída em string base64 PNG."""
    img_bytes = tensor_to_bytes(tensor, orig_size)
    return base64.b64encode(img_bytes).decode("utf-8")


def _apply_clahe(img: Image.Image) -> Image.Image:
    """
    Equalização de histograma adaptativa simples.
    Melhora o contraste do raio-X sem bibliotecas extras como OpenCV.
    """
    try:
        import cv2
        arr = np.array(img)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        arr = clahe.apply(arr)
        return Image.fromarray(arr)
    except ImportError:
        # Sem OpenCV: usa equalização simples do PIL
        return ImageOps.equalize(img)
