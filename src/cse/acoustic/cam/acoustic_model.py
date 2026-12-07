"""CAM-001 Acoustic Model (PRD-028 §2, §3, §7-16, §18, §19).

Integrates:
- Phoneme Encoder
- 128-d Style Embedding & 64-d Speaker Embedding with lightweight Learned Mixer
- 32-d Primary Intent Embedding broadcast across sequence
- FastSpeech2-style Variance Adaptor (Duration, Length Regulator, Pitch, Energy)
- Frame-level Non-Autoregressive Acoustic Decoder
"""

from __future__ import annotations

import torch
import torch.nn as nn

from cse.acoustic.cam.config import CAMConfig
from cse.acoustic.cam.modules.conditioning import (
    PrimaryIntentEmbedding,
    SpeakerEmbedding,
    SpeakerStyleMixer,
    StyleEmbedding,
)
from cse.acoustic.cam.modules.decoder import AcousticDecoder
from cse.acoustic.cam.modules.encoder import PhonemeEncoder
from cse.acoustic.cam.modules.variance_adaptor import VarianceAdaptor


class CamAcousticModel(nn.Module):
    """The Claire Acoustic Model (CAM-001) Trunk."""

    def __init__(self, config: CAMConfig | None = None) -> None:
        super().__init__()
        self.config = config or CAMConfig()

        d_model = self.config.d_model

        # 1. Phoneme Encoder
        self.encoder = PhonemeEncoder(
            vocab_size=self.config.vocab_size,
            d_model=d_model,
            num_layers=self.config.encoder_layers,
            num_heads=self.config.encoder_heads,
            conv_filter_size=self.config.conv_filter_size,
            conv_kernel_size=self.config.conv_kernel_size,
            dropout=self.config.dropout,
        )

        # 2. Conditioning modules
        self.style_embedding = StyleEmbedding(
            num_styles=8,
            style_dim=self.config.style_dim,  # 128
        )
        self.speaker_embedding = SpeakerEmbedding(
            num_speakers=16,
            speaker_dim=self.config.speaker_dim,  # 64
        )
        self.speaker_style_mixer = SpeakerStyleMixer(
            speaker_dim=self.config.speaker_dim,  # 64
            style_dim=self.config.style_dim,      # 128
            d_model=d_model,
        )
        # Primary intent is strictly separate from speaker/style mixer
        self.intent_embedding = PrimaryIntentEmbedding(
            num_intents=4,
            intent_dim=self.config.intent_dim,  # 32
            d_model=d_model,
        )

        # 3. Variance Adaptor
        self.variance_adaptor = VarianceAdaptor(
            d_model=d_model,
            contour_dim=self.config.contour_dim,
            emphasis_dim=self.config.emphasis_dim,
            dropout=self.config.dropout,
        )

        # 4. Acoustic Decoder
        self.decoder = AcousticDecoder(
            d_model=d_model,
            n_mels=self.config.n_mels,
            num_layers=self.config.decoder_layers,
            num_heads=self.config.decoder_heads,
            conv_filter_size=self.config.conv_filter_size,
            conv_kernel_size=self.config.conv_kernel_size,
            dropout=self.config.dropout,
        )

    def forward(
        self,
        phoneme_ids: torch.Tensor,                # [B, T_phone] int64
        speaker_id: torch.Tensor,                 # [B] int64
        style_id: torch.Tensor,                   # [B] int64
        intent_id: torch.Tensor,                  # [B] int64
        pace: torch.Tensor,                       # [B] float32
        pitch_contour_id: torch.Tensor,           # [B] int64
        emphasis_id: torch.Tensor,                # [B] int64
        style_vector: torch.Tensor | None = None, # [B, 128] float32 (optional)
        target_durations: torch.Tensor | None = None,
        target_pitch: torch.Tensor | None = None,
        target_energy: torch.Tensor | None = None,
        phoneme_lens: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Acoustic forward pass producing mel-spectrogram features and durations.

        Returns:
            mel_output: [B, T_frames, n_mels] (e.g. [1, T_frames, 100])
            durations: [B, T_phone] (predicted phoneme durations)
        """
        B, T_phone = phoneme_ids.shape

        phone_mask: torch.Tensor | None = None
        if phoneme_lens is not None:
            phone_range = torch.arange(T_phone, device=phoneme_ids.device).unsqueeze(0)
            phone_mask = phone_range < phoneme_lens.unsqueeze(1)  # [B, T_phone]

        # 1. Encode phonemes with strict padding mask during variable-length training
        enc_out = self.encoder(phoneme_ids, mask=phone_mask)  # [B, T_phone, d_model]

        # 2. Extract Speaker & Style Embeddings and mix through lightweight mixer
        style_emb = self.style_embedding(style_id=style_id, style_vector=style_vector)  # [B, 128]
        speaker_emb = self.speaker_embedding(speaker_id)                                # [B, 64]
        spk_style_cond = self.speaker_style_mixer(speaker_emb, style_emb)               # [B, d_model]

        # 3. Extract Primary Intent Embedding (broadcast across sequence)
        intent_cond = self.intent_embedding(intent_id, seq_len=T_phone)                # [B, T_phone, d_model]

        # 4. Inject conditioning into phoneme representations
        h = enc_out + spk_style_cond.unsqueeze(1) + intent_cond
        if phone_mask is not None:
            h = h * phone_mask.unsqueeze(-1).to(dtype=h.dtype)

        # 5. Variance Adaptation (Duration, Length Regulation, Pitch Contour, Emphasis)
        adapted_hidden, durations, log_dur_pred, pitch_pred, energy_pred = self.variance_adaptor(
            encoder_output=h,
            pace=pace,
            pitch_contour_id=pitch_contour_id,
            emphasis_id=emphasis_id,
            target_durations=target_durations,
            target_pitch=target_pitch,
            target_energy=target_energy,
            phoneme_lens=phoneme_lens,
        )

        # Compute frame-level decoder mask whenever sequence length information is available
        frame_mask: torch.Tensor | None = None
        if phoneme_lens is not None or target_durations is not None:
            active_durs = target_durations if target_durations is not None else durations
            if phone_mask is not None:
                active_durs = torch.where(phone_mask, active_durs, torch.zeros_like(active_durs))
            frame_lens = active_durs.sum(dim=-1)  # [B]
            T_frames = adapted_hidden.shape[1]
            frame_range = torch.arange(T_frames, device=adapted_hidden.device).unsqueeze(0)
            frame_mask = frame_range < frame_lens.unsqueeze(1)  # [B, T_frames]

        # 6. Decode into 100-channel mel-spectrogram (+ PostNet refinement)
        mel_output, mel_before = self.decoder.forward_with_coarse(adapted_hidden, mask=frame_mask)

        return CamAcousticOutput(
            mel=mel_output,
            durations=durations,
            log_dur_pred=log_dur_pred,
            pitch_pred=pitch_pred,
            energy_pred=energy_pred,
            mel_before=mel_before,
        )

    def count_parameters(self) -> int:
        """Count total trainable parameters."""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)


from dataclasses import dataclass


@dataclass
class CamAcousticOutput:
    """Output container for CAM Acoustic Model forward pass."""

    mel: torch.Tensor
    durations: torch.Tensor
    log_dur_pred: torch.Tensor
    pitch_pred: torch.Tensor
    energy_pred: torch.Tensor
    mel_before: torch.Tensor | None = None

    def __iter__(self):
        """Allow unpacking as (mel, durations) for inference/ONNX compatibility."""
        return iter((self.mel, self.durations))

    def __getitem__(self, idx: int):
        return (
            self.mel,
            self.durations,
            self.log_dur_pred,
            self.pitch_pred,
            self.energy_pred,
        )[idx]

    def as_tuple(self) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        return (
            self.mel,
            self.durations,
            self.log_dur_pred,
            self.pitch_pred,
            self.energy_pred,
        )
