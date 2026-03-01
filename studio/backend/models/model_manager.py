"""Model download and management for VoiceLab."""

import asyncio
import logging
import os
import shutil
from pathlib import Path
from typing import Callable, Optional
from dataclasses import dataclass
from enum import Enum

import aiohttp

logger = logging.getLogger(__name__)


class ModelType(str, Enum):
    TTS = "tts"
    WHISPER = "whisper"


@dataclass
class ModelInfo:
    id: str
    name: str
    type: ModelType
    size_mb: int
    description: str
    url: str
    files: list[str]
    installed: bool = False


AVAILABLE_MODELS = {
    "qwen3-tts-0.6b": ModelInfo(
        id="qwen3-tts-0.6b",
        name="Qwen3-TTS 0.6B",
        type=ModelType.TTS,
        size_mb=1200,
        description="Fast, efficient voice cloning model (0.6B parameters)",
        url="Qwen/Qwen3-TTS-12Hz-0.6B-Base",
        files=["model.safetensors", "config.json", "tokenizer.json"],
    ),
    "qwen3-tts-1.7b": ModelInfo(
        id="qwen3-tts-1.7b",
        name="Qwen3-TTS 1.7B",
        type=ModelType.TTS,
        size_mb=3400,
        description="High-quality voice cloning model (1.7B parameters)",
        url="Qwen/Qwen3-TTS-12Hz-1.7B-Base",
        files=["model.safetensors", "config.json", "tokenizer.json"],
    ),
    "whisper-base": ModelInfo(
        id="whisper-base",
        name="Whisper Base",
        type=ModelType.WHISPER,
        size_mb=150,
        description="Fast transcription model, good for most use cases",
        url="openai/whisper-base",
        files=["model.safetensors", "config.json", "tokenizer.json"],
    ),
    "whisper-small": ModelInfo(
        id="whisper-small",
        name="Whisper Small",
        type=ModelType.WHISPER,
        size_mb=500,
        description="Better accuracy transcription model",
        url="openai/whisper-small",
        files=["model.safetensors", "config.json", "tokenizer.json"],
    ),
}


class ModelManager:
    """Manages AI model downloads and lifecycle."""

    def __init__(self, models_dir: Path):
        self.models_dir = models_dir
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self._download_progress: dict[str, float] = {}
        self._download_callbacks: dict[str, list[Callable[[float], None]]] = {}

    def get_model_path(self, model_id: str) -> Path:
        return self.models_dir / model_id

    def is_model_installed(self, model_id: str) -> bool:
        model_path = self.get_model_path(model_id)
        if not model_path.exists():
            return False
        marker_file = model_path / ".installed"
        return marker_file.exists()

    def list_available_models(self) -> list[ModelInfo]:
        models = []
        for model_id, info in AVAILABLE_MODELS.items():
            info.installed = self.is_model_installed(model_id)
            models.append(info)
        return models

    def list_installed_models(self, model_type: Optional[ModelType] = None) -> list[ModelInfo]:
        installed = []
        for model_id, info in AVAILABLE_MODELS.items():
            if self.is_model_installed(model_id):
                if model_type is None or info.type == model_type:
                    info.installed = True
                    installed.append(info)
        return installed

    def get_download_progress(self, model_id: str) -> Optional[float]:
        return self._download_progress.get(model_id)

    async def download_model(
        self,
        model_id: str,
        progress_callback: Optional[Callable[[float], None]] = None,
    ) -> bool:
        if model_id not in AVAILABLE_MODELS:
            raise ValueError(f"Unknown model: {model_id}")

        if self.is_model_installed(model_id):
            logger.info("Model %s already installed", model_id)
            return True

        model_info = AVAILABLE_MODELS[model_id]
        model_path = self.get_model_path(model_id)
        model_path.mkdir(parents=True, exist_ok=True)

        logger.info("Downloading model %s from %s", model_id, model_info.url)
        self._download_progress[model_id] = 0.0

        try:
            from huggingface_hub import snapshot_download

            def progress_handler(progress: float):
                self._download_progress[model_id] = progress
                if progress_callback:
                    progress_callback(progress)

            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: snapshot_download(
                    repo_id=model_info.url,
                    local_dir=str(model_path),
                    local_dir_use_symlinks=False,
                ),
            )

            marker_file = model_path / ".installed"
            marker_file.touch()

            self._download_progress[model_id] = 100.0
            if progress_callback:
                progress_callback(100.0)

            logger.info("Model %s downloaded successfully", model_id)
            return True

        except Exception as e:
            logger.error("Failed to download model %s: %s", model_id, e)
            if model_path.exists():
                shutil.rmtree(model_path)
            del self._download_progress[model_id]
            raise

    async def delete_model(self, model_id: str) -> bool:
        model_path = self.get_model_path(model_id)
        if model_path.exists():
            shutil.rmtree(model_path)
            logger.info("Model %s deleted", model_id)
            return True
        return False

    def get_active_tts_model(self) -> Optional[str]:
        installed = self.list_installed_models(ModelType.TTS)
        if installed:
            return installed[0].id
        return None

    def get_active_whisper_model(self) -> Optional[str]:
        installed = self.list_installed_models(ModelType.WHISPER)
        if installed:
            return installed[0].id
        return None
