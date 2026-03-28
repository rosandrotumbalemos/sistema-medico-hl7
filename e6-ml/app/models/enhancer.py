"""
enhancer.py — Modelo de realce e reconstrução de raio-X

Funciona como um "filtro inteligente":
  - Recebe uma imagem de raio-X (possivelmente com ruído ou baixa qualidade).
  - Passa por uma série de camadas que aprendem a remover artefatos,
    aumentar contraste e realçar estruturas pulmonares.
  - Devolve a imagem com a mesma resolução, porém mais nítida e com
    melhor contraste para avaliação clínica.

Arquitetura: U-Net autoencoder com blocos residuais e atenção.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class ResidualBlock(nn.Module):
    """
    Bloco residual: aprende o que MUDAR na imagem, não a imagem toda.
    Isso acelera o treinamento e melhora resultados.
    """

    def __init__(self, channels: int):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(channels, channels, 3, padding=1, bias=False),
            nn.InstanceNorm2d(channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(channels, channels, 3, padding=1, bias=False),
            nn.InstanceNorm2d(channels),
        )
        self.relu = nn.ReLU(inplace=True)

    def forward(self, x):
        return self.relu(x + self.block(x))


class ChannelAttention(nn.Module):
    """
    Mecanismo de atenção: diz ao modelo quais "canais de informação"
    são mais importantes para realçar.
    """

    def __init__(self, channels: int, reduction: int = 8):
        super().__init__()
        self.avg_pool = nn.AdaptiveAvgPool2d(1)
        self.fc = nn.Sequential(
            nn.Linear(channels, channels // reduction, bias=False),
            nn.ReLU(inplace=True),
            nn.Linear(channels // reduction, channels, bias=False),
            nn.Sigmoid(),
        )

    def forward(self, x):
        b, c, _, _ = x.size()
        y = self.avg_pool(x).view(b, c)
        y = self.fc(y).view(b, c, 1, 1)
        return x * y


class EncoderBlock(nn.Module):
    """Comprime a imagem pela metade, extraindo features."""

    def __init__(self, in_ch: int, out_ch: int):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, 4, stride=2, padding=1, bias=False),
            nn.InstanceNorm2d(out_ch),
            nn.LeakyReLU(0.2, inplace=True),
            ResidualBlock(out_ch),
        )

    def forward(self, x):
        return self.conv(x)


class DecoderBlock(nn.Module):
    """Expande de volta ao tamanho original."""

    def __init__(self, in_ch: int, out_ch: int, use_attention: bool = False):
        super().__init__()
        self.up = nn.Sequential(
            nn.ConvTranspose2d(in_ch, out_ch, 4, stride=2, padding=1, bias=False),
            nn.InstanceNorm2d(out_ch),
            nn.ReLU(inplace=True),
            ResidualBlock(out_ch),
        )
        self.attention = ChannelAttention(out_ch) if use_attention else nn.Identity()

    def forward(self, x, skip=None):
        x = self.up(x)
        if skip is not None:
            # Ajusta tamanho e combina com o encoder
            if x.size() != skip.size():
                x = F.interpolate(x, size=skip.shape[2:], mode='bilinear', align_corners=False)
            x = x + skip
        return self.attention(x)


class XRayEnhancer(nn.Module):
    """
    Modelo completo de realce de raio-X.

    Entrada : tensor (batch, 1, H, W) — raio-X original em cinza
    Saída   : tensor (batch, 1, H, W) — raio-X realçado [0,1]
    """

    def __init__(self, in_channels: int = 1, base_features: int = 32):
        super().__init__()
        f = base_features

        # Pré-processamento inicial
        self.head = nn.Sequential(
            nn.Conv2d(in_channels, f, 7, padding=3, bias=False),
            nn.InstanceNorm2d(f),
            nn.ReLU(inplace=True),
        )

        # Encoder
        self.enc1 = EncoderBlock(f,      f * 2)   # /2
        self.enc2 = EncoderBlock(f * 2,  f * 4)   # /4
        self.enc3 = EncoderBlock(f * 4,  f * 8)   # /8

        # Gargalo com blocos residuais
        self.bottleneck = nn.Sequential(
            ResidualBlock(f * 8),
            ResidualBlock(f * 8),
            ResidualBlock(f * 8),
        )

        # Decoder
        self.dec3 = DecoderBlock(f * 8, f * 4,  use_attention=True)
        self.dec2 = DecoderBlock(f * 4, f * 2,  use_attention=True)
        self.dec1 = DecoderBlock(f * 2, f,       use_attention=False)

        # Saída final
        self.tail = nn.Sequential(
            nn.Conv2d(f, f, 3, padding=1, bias=False),
            nn.InstanceNorm2d(f),
            nn.ReLU(inplace=True),
            nn.Conv2d(f, in_channels, 7, padding=3),
            nn.Sigmoid(),
        )

    def forward(self, x):
        # Salva entrada para conexão residual global
        identity = x

        x0  = self.head(x)
        e1  = self.enc1(x0)
        e2  = self.enc2(e1)
        e3  = self.enc3(e2)

        b   = self.bottleneck(e3)

        d3  = self.dec3(b,  skip=e2)
        d2  = self.dec2(d3, skip=e1)
        d1  = self.dec1(d2, skip=x0)

        out = self.tail(d1)

        # Conexão residual: modelo aprende o "delta" a adicionar
        return torch.clamp(out + identity * 0.3, 0.0, 1.0)
