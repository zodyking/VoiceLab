"""Dataset loading and preprocessing."""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional

logger = logging.getLogger(__name__)


@dataclass
class Sample:
    """Training sample."""
    audio_path: Path
    text: str
    speaker_id: int = 0


class TTSDataset:
    """Dataset for TTS training."""

    def __init__(
        self,
        dataset_path: Path,
        language: str = "en",
        sample_rate: int = 22050,
    ):
        self.dataset_path = Path(dataset_path)
        self.language = language
        self.sample_rate = sample_rate
        self.samples: list[Sample] = []

    def load(self) -> int:
        """Load dataset from disk.
        
        Returns number of samples loaded.
        """
        meta_path = self.dataset_path / "metadata.json"
        if not meta_path.exists():
            logger.error("Dataset metadata not found: %s", meta_path)
            return 0

        with open(meta_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)

        audio_dir = self.dataset_path / "audio"
        self.samples = []

        for sample_data in metadata.get("samples", []):
            if not sample_data.get("transcribed"):
                continue

            audio_path = audio_dir / sample_data["filename"]
            if not audio_path.exists():
                logger.warning("Audio file not found: %s", audio_path)
                continue

            transcript = sample_data.get("transcript", "").strip()
            if not transcript:
                continue

            self.samples.append(Sample(
                audio_path=audio_path,
                text=transcript,
                speaker_id=0,
            ))

        logger.info("Loaded %d samples from dataset", len(self.samples))
        return len(self.samples)

    def __len__(self) -> int:
        return len(self.samples)

    def __iter__(self) -> Iterator[Sample]:
        return iter(self.samples)

    def split(self, val_ratio: float = 0.1) -> tuple["TTSDataset", "TTSDataset"]:
        """Split dataset into training and validation sets."""
        n_val = max(1, int(len(self.samples) * val_ratio))
        n_train = len(self.samples) - n_val

        train_dataset = TTSDataset(
            self.dataset_path,
            self.language,
            self.sample_rate,
        )
        train_dataset.samples = self.samples[:n_train]

        val_dataset = TTSDataset(
            self.dataset_path,
            self.language,
            self.sample_rate,
        )
        val_dataset.samples = self.samples[n_train:]

        return train_dataset, val_dataset


def create_filelist(dataset: TTSDataset, output_path: Path):
    """Create a filelist for training."""
    with open(output_path, "w", encoding="utf-8") as f:
        for sample in dataset.samples:
            f.write(f"{sample.audio_path}|{sample.text}|{sample.speaker_id}\n")
    
    logger.info("Created filelist with %d entries: %s", len(dataset), output_path)
