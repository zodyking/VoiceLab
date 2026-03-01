"""Piper TTS synthesizer wrapper."""

import asyncio
import json
import logging
import subprocess
import wave
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Optional

_LOGGER = logging.getLogger(__name__)


@dataclass
class VoiceConfig:
    """Configuration for a voice model."""
    
    name: str
    model_path: Path
    config_path: Path
    sample_rate: int = 22050
    num_speakers: int = 1
    speaker_id_map: dict[str, int] | None = None
    language: str = "en"

    @classmethod
    def from_model_path(cls, model_path: Path) -> "VoiceConfig":
        """Load voice config from model path."""
        config_path = model_path.with_suffix(".onnx.json")
        if not config_path.exists():
            config_path = model_path.parent / f"{model_path.stem}.json"
        
        config_data = {}
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                config_data = json.load(f)
        
        audio_config = config_data.get("audio", {})
        sample_rate = audio_config.get("sample_rate", 22050)
        
        num_speakers = config_data.get("num_speakers", 1)
        speaker_id_map = config_data.get("speaker_id_map")
        
        language = "en"
        if "language" in config_data:
            lang_info = config_data["language"]
            if isinstance(lang_info, dict):
                language = lang_info.get("code", "en")
            else:
                language = lang_info
        
        return cls(
            name=model_path.stem,
            model_path=model_path,
            config_path=config_path,
            sample_rate=sample_rate,
            num_speakers=num_speakers,
            speaker_id_map=speaker_id_map,
            language=language,
        )


class PiperSynthesizer:
    """Synthesizer using Piper binary."""

    def __init__(
        self,
        piper_path: Path,
        data_dir: Path,
        default_voice: str = "en_US-lessac-medium",
    ):
        self.piper_path = piper_path
        self.data_dir = data_dir
        self.default_voice = default_voice
        self._voices: dict[str, VoiceConfig] = {}
        self._lock = asyncio.Lock()

    async def initialize(self) -> None:
        """Initialize synthesizer and scan for voices."""
        await self._scan_voices()

    async def _scan_voices(self) -> None:
        """Scan data directory for available voices."""
        self._voices.clear()
        
        if not self.data_dir.exists():
            _LOGGER.warning("Data directory does not exist: %s", self.data_dir)
            return

        for model_path in self.data_dir.rglob("*.onnx"):
            try:
                config = VoiceConfig.from_model_path(model_path)
                self._voices[config.name] = config
                _LOGGER.info("Found voice: %s", config.name)
            except Exception as e:
                _LOGGER.warning("Failed to load voice %s: %s", model_path, e)

    def get_voices(self) -> list[VoiceConfig]:
        """Return list of available voices."""
        return list(self._voices.values())

    def get_voice(self, name: str) -> Optional[VoiceConfig]:
        """Get voice config by name."""
        return self._voices.get(name)

    async def synthesize(
        self,
        text: str,
        voice: Optional[str] = None,
        speaker: int = 0,
        length_scale: float = 1.0,
        noise_scale: float = 0.667,
        noise_w: float = 0.333,
    ) -> tuple[bytes, int]:
        """Synthesize text to PCM audio.
        
        Returns:
            Tuple of (pcm_audio_bytes, sample_rate)
        """
        voice_name = voice or self.default_voice
        voice_config = self._voices.get(voice_name)
        
        if voice_config is None:
            _LOGGER.warning("Voice not found: %s, using default", voice_name)
            if self._voices:
                voice_config = next(iter(self._voices.values()))
            else:
                raise ValueError(f"No voices available")

        async with self._lock:
            return await self._run_piper(
                text,
                voice_config,
                speaker,
                length_scale,
                noise_scale,
                noise_w,
            )

    async def _run_piper(
        self,
        text: str,
        voice_config: VoiceConfig,
        speaker: int,
        length_scale: float,
        noise_scale: float,
        noise_w: float,
    ) -> tuple[bytes, int]:
        """Run Piper binary to synthesize text."""
        cmd = [
            str(self.piper_path),
            "--model", str(voice_config.model_path),
            "--config", str(voice_config.config_path),
            "--output-raw",
            "--length_scale", str(length_scale),
            "--noise_scale", str(noise_scale),
            "--noise_w", str(noise_w),
        ]
        
        if voice_config.num_speakers > 1:
            cmd.extend(["--speaker", str(speaker)])

        _LOGGER.debug("Running Piper: %s", " ".join(cmd))

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        stdout, stderr = await process.communicate(text.encode("utf-8"))

        if process.returncode != 0:
            _LOGGER.error("Piper failed: %s", stderr.decode("utf-8", errors="replace"))
            raise RuntimeError(f"Piper synthesis failed: {stderr.decode()}")

        return stdout, voice_config.sample_rate


class OnnxSynthesizer:
    """Direct ONNX Runtime synthesizer (no Piper binary)."""

    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self._voices: dict[str, VoiceConfig] = {}
        self._sessions: dict[str, "ort.InferenceSession"] = {}

    async def initialize(self) -> None:
        """Initialize and load models."""
        try:
            import onnxruntime as ort
            self._ort = ort
        except ImportError:
            _LOGGER.error("onnxruntime not installed")
            raise

        await self._scan_voices()

    async def _scan_voices(self) -> None:
        """Scan for ONNX voice models."""
        self._voices.clear()
        
        if not self.data_dir.exists():
            return

        for model_path in self.data_dir.rglob("*.onnx"):
            try:
                config = VoiceConfig.from_model_path(model_path)
                self._voices[config.name] = config
            except Exception as e:
                _LOGGER.warning("Failed to load voice %s: %s", model_path, e)

    def get_voices(self) -> list[VoiceConfig]:
        """Return available voices."""
        return list(self._voices.values())

    async def synthesize(
        self,
        text: str,
        voice: Optional[str] = None,
        speaker: int = 0,
    ) -> tuple[bytes, int]:
        """Synthesize text using ONNX Runtime.
        
        Note: This is a placeholder. Full implementation requires
        phonemization and model-specific input preparation.
        """
        raise NotImplementedError(
            "Direct ONNX synthesis requires phonemization pipeline. "
            "Use PiperSynthesizer with Piper binary instead."
        )
