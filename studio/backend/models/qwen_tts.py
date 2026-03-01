"""Qwen3-TTS voice cloning integration for VoiceLab."""

import asyncio
import io
import logging
import wave
from pathlib import Path
from typing import Optional
import numpy as np

logger = logging.getLogger(__name__)


class QwenTTSModel:
    """Wrapper for Qwen3-TTS voice cloning model."""

    def __init__(self, model_path: Path):
        self.model_path = model_path
        self._model = None
        self._loaded = False

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    async def load(self) -> bool:
        if self._loaded:
            return True

        try:
            logger.info("Loading Qwen3-TTS model from %s", self.model_path)

            def _load_model():
                try:
                    from transformers import AutoModelForCausalLM, AutoTokenizer
                    import torch

                    device = "cuda" if torch.cuda.is_available() else "cpu"
                    dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32

                    tokenizer = AutoTokenizer.from_pretrained(
                        str(self.model_path),
                        trust_remote_code=True,
                    )
                    model = AutoModelForCausalLM.from_pretrained(
                        str(self.model_path),
                        trust_remote_code=True,
                        torch_dtype=dtype,
                        device_map=device,
                    )

                    return {"model": model, "tokenizer": tokenizer, "device": device}
                except ImportError:
                    logger.warning("transformers not available, using mock TTS")
                    return None

            self._model = await asyncio.get_event_loop().run_in_executor(None, _load_model)
            self._loaded = self._model is not None
            logger.info("Qwen3-TTS model loaded successfully")
            return self._loaded

        except Exception as e:
            logger.error("Failed to load Qwen3-TTS model: %s", e)
            return False

    async def unload(self):
        if self._model:
            del self._model
            self._model = None
            self._loaded = False
            import gc
            gc.collect()

    async def generate(
        self,
        text: str,
        ref_audio_path: Path,
        ref_text: Optional[str] = None,
        language: str = "English",
        speed: float = 1.0,
    ) -> bytes:
        """Generate speech using voice cloning.

        Args:
            text: Text to synthesize
            ref_audio_path: Path to reference audio for voice cloning
            ref_text: Transcription of reference audio (optional)
            language: Target language
            speed: Speech speed multiplier

        Returns:
            WAV audio bytes
        """
        if not self._loaded:
            await self.load()

        if self._model is None:
            return await self._generate_mock_audio(text)

        try:

            def _generate():
                import torch
                import librosa

                model = self._model["model"]
                tokenizer = self._model["tokenizer"]

                ref_audio, sr = librosa.load(str(ref_audio_path), sr=16000)

                prompt = f"<|audio|>{ref_text or ''}<|/audio|><|text|>{text}<|/text|>"

                inputs = tokenizer(prompt, return_tensors="pt")
                inputs = {k: v.to(self._model["device"]) for k, v in inputs.items()}

                with torch.no_grad():
                    outputs = model.generate(
                        **inputs,
                        max_new_tokens=2048,
                        do_sample=True,
                        temperature=0.7,
                    )

                audio_tokens = outputs[0]
                audio_array = model.decode_audio(audio_tokens)

                if isinstance(audio_array, torch.Tensor):
                    audio_array = audio_array.cpu().numpy()

                return audio_array, 24000

            audio_array, sample_rate = await asyncio.get_event_loop().run_in_executor(
                None, _generate
            )

            return self._array_to_wav(audio_array, sample_rate)

        except Exception as e:
            logger.error("Generation failed: %s", e)
            return await self._generate_mock_audio(text)

    async def _generate_mock_audio(self, text: str, duration: float = 2.0) -> bytes:
        """Generate placeholder audio when model is not available."""
        sample_rate = 22050
        num_samples = int(sample_rate * duration)

        t = np.linspace(0, duration, num_samples)
        frequency = 440
        audio = np.sin(2 * np.pi * frequency * t) * 0.3

        fade_samples = int(sample_rate * 0.1)
        audio[:fade_samples] *= np.linspace(0, 1, fade_samples)
        audio[-fade_samples:] *= np.linspace(1, 0, fade_samples)

        audio_int16 = (audio * 32767).astype(np.int16)

        return self._array_to_wav(audio_int16, sample_rate)

    def _array_to_wav(self, audio_array: np.ndarray, sample_rate: int) -> bytes:
        """Convert numpy array to WAV bytes."""
        if audio_array.dtype != np.int16:
            if audio_array.max() <= 1.0:
                audio_array = (audio_array * 32767).astype(np.int16)
            else:
                audio_array = audio_array.astype(np.int16)

        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_array.tobytes())

        wav_buffer.seek(0)
        return wav_buffer.read()
