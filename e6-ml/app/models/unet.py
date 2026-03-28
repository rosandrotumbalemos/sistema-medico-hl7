"""
unet.py — Arquitetura U-Net para segmentação de pulmões em raio-X

O U-Net funciona como um "olho treinado":
  - A metade esquerda (encoder) vai comprimindo a imagem, aprendendo
    o que há nela (texturas, bordas, formas).
  - A metade direita (decoder) vai expandindo de volta ao tamanho
    original, desenhando onde os pulmões estão.
  - As "skip connections" ligam os dois lados para não perder detalhes.

Resultado: uma máscara binária (branco = pulmão, preto = resto).
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class DoubleConv(nn.Module):
    """Dois blocos Conv → BatchNorm → ReLU em sequência."""

    def __init__(self, in_ch: int, out_ch: int):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
        )

    def forward(self, x):
        return self.block(x)


class Down(nn.Module):
    """Reduz resolução à metade + aprende features."""

    def __init__(self, in_ch: int, out_ch: int):
        super().__init__()
        self.pool_conv = nn.Sequential(
            nn.MaxPool2d(2),
            DoubleConv(in_ch, out_ch),
        )

    def forward(self, x):
        return self.pool_conv(x)


class Up(nn.Module):
    """Dobra resolução + combina com informação do encoder."""

    def __init__(self, in_ch: int, out_ch: int):
        super().__init__()
        self.up   = nn.ConvTranspose2d(in_ch, in_ch // 2, kernel_size=2, stride=2)
        self.conv = DoubleConv(in_ch, out_ch)

    def forward(self, x1, x2):
        x1 = self.up(x1)
        # Ajusta tamanho caso haja diferença de pixels (imagens não divisíveis por 2^n)
        diff_h = x2.size(2) - x1.size(2)
        diff_w = x2.size(3) - x1.size(3)
        x1 = F.pad(x1, [diff_w // 2, diff_w - diff_w // 2,
                         diff_h // 2, diff_h - diff_h // 2])
        x = torch.cat([x2, x1], dim=1)
        return self.conv(x)


class UNet(nn.Module):
    """
    U-Net completo para segmentação de pulmões.

    Entrada : tensor (batch, 1, H, W) — imagem em escala de cinza
    Saída   : tensor (batch, 1, H, W) — máscara de probabilidade [0,1]
    """

    def __init__(self, in_channels: int = 1, out_channels: int = 1, features: int = 64):
        super().__init__()

        # Encoder (comprime a imagem)
        self.inc   = DoubleConv(in_channels, features)        # 64
        self.down1 = Down(features,      features * 2)        # 128
        self.down2 = Down(features * 2,  features * 4)        # 256
        self.down3 = Down(features * 4,  features * 8)        # 512

        # Gargalo (centro do U)
        self.bottleneck = Down(features * 8, features * 16)   # 1024

        # Decoder (expande de volta)
        self.up1 = Up(features * 16, features * 8)
        self.up2 = Up(features * 8,  features * 4)
        self.up3 = Up(features * 4,  features * 2)
        self.up4 = Up(features * 2,  features)

        # Camada final: transforma em máscara
        self.out_conv = nn.Conv2d(features, out_channels, kernel_size=1)

    def forward(self, x):
        # Encoder
        x1 = self.inc(x)
        x2 = self.down1(x1)
        x3 = self.down2(x2)
        x4 = self.down3(x3)
        x5 = self.bottleneck(x4)

        # Decoder com skip connections
        x = self.up1(x5, x4)
        x = self.up2(x,  x3)
        x = self.up3(x,  x2)
        x = self.up4(x,  x1)

        return torch.sigmoid(self.out_conv(x))
