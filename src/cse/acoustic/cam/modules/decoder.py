"""CAM-001 Acoustic Decoder Trunk (PRD-028 §2, §13).

Consumes adapted frame hidden representations and generates 100-channel
mel-spectrogram acoustic features.
"""

from __future__ import annotations

import torch
import torch.nn as nn
from cse.acoustic.cam.modules.encoder import FFTBlock, PositionalEncoding


class MelPostNet(nn.Module):
    """5-layer 1D Convolutional PostNet refining spectral detail & formant sharpness."""

    def __init__(
        self,
        n_mels: int = 100,
        channels: int = 256,
        kernel_size: int = 5,
        num_layers: int = 5,
        dropout: float = 0.1,
    ) -> None:
        super().__init__()
        padding = (kernel_size - 1) // 2
        convs: list[nn.Module] = []
        for idx in range(num_layers):
            in_ch = n_mels if idx == 0 else channels
            out_ch = n_mels if idx == num_layers - 1 else channels
            convs.append(
                nn.Sequential(
                    nn.Conv1d(in_ch, out_ch, kernel_size=kernel_size, padding=padding),
                    nn.Tanh() if idx < num_layers - 1 else nn.Identity(),
                    nn.Dropout(dropout) if idx < num_layers - 1 else nn.Identity(),
                )
            )
        self.layers = nn.ModuleList(convs)

    def forward(self, mel: torch.Tensor, mask: torch.Tensor | None = None) -> torch.Tensor:
        """Compute residual mel refinement from coarse mel [B, T_frames, n_mels]."""
        m3 = mask.unsqueeze(1).to(dtype=mel.dtype) if (mask is not None and mask.ndim == 2) else None
        x = mel.transpose(1, 2)  # [B, n_mels, T_frames]
        if m3 is not None:
            x = x * m3
        for layer in self.layers:
            x = layer(x)
            if m3 is not None:
                x = x * m3
        return x.transpose(1, 2)  # [B, T_frames, n_mels]


class AcousticDecoder(nn.Module):
    """Non-autoregressive frame decoder producing 100-channel mel-spectrogram."""

    def __init__(
        self,
        d_model: int = 192,
        n_mels: int = 100,
        num_layers: int = 4,
        num_heads: int = 4,
        conv_filter_size: int = 768,
        conv_kernel_size: int = 5,
        dropout: float = 0.1,
        postnet_channels: int = 256,
    ) -> None:
        super().__init__()
        self.pos_enc = PositionalEncoding(d_model)
        self.layers = nn.ModuleList([
            FFTBlock(
                d_model=d_model,
                n_heads=num_heads,
                conv_filter_size=conv_filter_size,
                conv_kernel_size=conv_kernel_size,
                dropout=dropout,
            )
            for _ in range(num_layers)
        ])
        self.layer_norm = nn.LayerNorm(d_model)
        self.mel_linear = nn.Linear(d_model, n_mels)
        self.postnet = MelPostNet(n_mels=n_mels, channels=postnet_channels, dropout=dropout)

    def forward_with_coarse(
        self, x: torch.Tensor, mask: torch.Tensor | None = None
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Decode frame representations returning both (mel_post, mel_before)."""
        x = self.pos_enc(x)
        for layer in self.layers:
            x = layer(x, mask=mask)
        x = self.layer_norm(x)
        if mask is not None and mask.ndim == 2:
            x = x * mask.unsqueeze(-1).to(dtype=x.dtype)
        mel_before = self.mel_linear(x)
        if mask is not None and mask.ndim == 2:
            mel_before = mel_before * mask.unsqueeze(-1).to(dtype=mel_before.dtype)
        mel_post = mel_before + self.postnet(mel_before, mask=mask)
        return mel_post, mel_before

    def forward(self, x: torch.Tensor, mask: torch.Tensor | None = None) -> torch.Tensor:
        """Decode frame representations into refined mel-spectrogram [B, T_frames, n_mels]."""
        mel_post, _ = self.forward_with_coarse(x, mask=mask)
        return mel_post
