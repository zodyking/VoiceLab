"""Training configuration."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class AudioConfig:
    """Audio processing configuration."""
    sample_rate: int = 22050
    hop_length: int = 256
    win_length: int = 1024
    n_fft: int = 1024
    n_mels: int = 80
    mel_fmin: float = 0.0
    mel_fmax: float = 8000.0


@dataclass
class ModelConfig:
    """VITS model configuration."""
    inter_channels: int = 192
    hidden_channels: int = 192
    filter_channels: int = 768
    n_heads: int = 2
    n_layers: int = 6
    kernel_size: int = 3
    p_dropout: float = 0.1
    resblock: str = "1"
    resblock_kernel_sizes: list[int] = field(default_factory=lambda: [3, 7, 11])
    resblock_dilation_sizes: list[list[int]] = field(
        default_factory=lambda: [[1, 3, 5], [1, 3, 5], [1, 3, 5]]
    )
    upsample_rates: list[int] = field(default_factory=lambda: [8, 8, 2, 2])
    upsample_initial_channel: int = 512
    upsample_kernel_sizes: list[int] = field(default_factory=lambda: [16, 16, 4, 4])
    n_speakers: int = 1
    gin_channels: int = 0


@dataclass
class TrainingConfig:
    """Training hyperparameters."""
    epochs: int = 100
    batch_size: int = 8
    learning_rate: float = 2e-4
    lr_decay: float = 0.999875
    warmup_epochs: int = 5
    grad_clip: float = 1.0
    seed: int = 42
    checkpoint_interval: int = 10
    eval_interval: int = 10
    log_interval: int = 100
    fp16: bool = True


@dataclass
class DatasetConfig:
    """Dataset configuration."""
    dataset_path: Path = Path("./data")
    filelist_path: Optional[Path] = None
    language: str = "en"
    text_cleaners: list[str] = field(default_factory=lambda: ["english_cleaners"])
    max_wav_length: float = 10.0
    min_wav_length: float = 0.5


@dataclass
class Config:
    """Complete training configuration."""
    audio: AudioConfig = field(default_factory=AudioConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    training: TrainingConfig = field(default_factory=TrainingConfig)
    dataset: DatasetConfig = field(default_factory=DatasetConfig)
    output_dir: Path = Path("./output")
    voice_name: str = "custom_voice"
