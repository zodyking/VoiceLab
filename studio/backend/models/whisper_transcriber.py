"""Whisper transcription integration for VoiceLab."""

import asyncio
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class TranscriptionResult:
    """Result of a transcription."""

    def __init__(self, text: str, language: str, segments: list[dict]):
        self.text = text
        self.language = language
        self.segments = segments


class WhisperTranscriber:
    """Wrapper for Whisper transcription model."""

    def __init__(self, model_path: Path):
        self.model_path = model_path
        self._model = None
        self._processor = None
        self._loaded = False

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    async def load(self) -> bool:
        if self._loaded:
            return True

        try:
            logger.info("Loading Whisper model from %s", self.model_path)

            def _load_model():
                try:
                    from transformers import WhisperProcessor, WhisperForConditionalGeneration
                    import torch

                    device = "cuda" if torch.cuda.is_available() else "cpu"

                    processor = WhisperProcessor.from_pretrained(str(self.model_path))
                    model = WhisperForConditionalGeneration.from_pretrained(
                        str(self.model_path)
                    ).to(device)

                    return {"model": model, "processor": processor, "device": device}
                except ImportError:
                    logger.warning("transformers not available, using fallback")
                    return None

            self._model = await asyncio.get_event_loop().run_in_executor(None, _load_model)
            self._loaded = self._model is not None
            logger.info("Whisper model loaded successfully")
            return self._loaded

        except Exception as e:
            logger.error("Failed to load Whisper model: %s", e)
            return False

    async def unload(self):
        if self._model:
            del self._model
            self._model = None
            self._loaded = False
            import gc
            gc.collect()

    async def transcribe(
        self,
        audio_path: Path,
        language: Optional[str] = None,
    ) -> TranscriptionResult:
        """Transcribe audio file.

        Args:
            audio_path: Path to audio file
            language: Language code (e.g., "en", "zh")

        Returns:
            TranscriptionResult with text and segments
        """
        if not self._loaded:
            await self.load()

        if self._model is None:
            return TranscriptionResult(
                text="[Transcription unavailable - model not loaded]",
                language="en",
                segments=[],
            )

        try:

            def _transcribe():
                import torch
                import librosa

                model = self._model["model"]
                processor = self._model["processor"]
                device = self._model["device"]

                audio, sr = librosa.load(str(audio_path), sr=16000)

                input_features = processor(
                    audio,
                    sampling_rate=16000,
                    return_tensors="pt",
                ).input_features.to(device)

                forced_decoder_ids = None
                if language:
                    forced_decoder_ids = processor.get_decoder_prompt_ids(
                        language=language, task="transcribe"
                    )

                with torch.no_grad():
                    predicted_ids = model.generate(
                        input_features,
                        forced_decoder_ids=forced_decoder_ids,
                        return_timestamps=True,
                    )

                transcription = processor.batch_decode(
                    predicted_ids, skip_special_tokens=True
                )[0]

                return TranscriptionResult(
                    text=transcription.strip(),
                    language=language or "en",
                    segments=[],
                )

            return await asyncio.get_event_loop().run_in_executor(None, _transcribe)

        except Exception as e:
            logger.error("Transcription failed: %s", e)
            return TranscriptionResult(
                text=f"[Transcription error: {e}]",
                language="en",
                segments=[],
            )
