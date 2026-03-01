"""Wyoming event handler for TTS requests."""

import asyncio
import logging
import math
import struct
from pathlib import Path
from typing import Optional

from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.event import Event
from wyoming.info import Attribution, Describe, Info, TtsProgram, TtsVoice
from wyoming.tts import Synthesize, SynthesizeStart, SynthesizeChunk, SynthesizeStop, SynthesizeStopped

from .piper_synthesizer import PiperSynthesizer, VoiceConfig

_LOGGER = logging.getLogger(__name__)


class TTSEventHandler:
    """Handles Wyoming TTS events."""

    def __init__(
        self,
        piper_path: Optional[Path] = None,
        data_dir: Optional[Path] = None,
        default_voice: str = "en_US-lessac-medium",
        sample_rate: int = 22050,
        sample_width: int = 2,
        channels: int = 1,
        length_scale: float = 1.0,
        noise_scale: float = 0.667,
        noise_w: float = 0.333,
    ):
        self.default_voice = default_voice
        self.sample_rate = sample_rate
        self.sample_width = sample_width
        self.channels = channels
        self.length_scale = length_scale
        self.noise_scale = noise_scale
        self.noise_w = noise_w
        
        self._streaming_text: list[str] = []
        self._synthesizer: Optional[PiperSynthesizer] = None
        
        if piper_path and data_dir:
            self._synthesizer = PiperSynthesizer(
                piper_path=piper_path,
                data_dir=data_dir,
                default_voice=default_voice,
            )

    async def initialize(self) -> None:
        """Initialize the synthesizer."""
        if self._synthesizer:
            await self._synthesizer.initialize()
            _LOGGER.info(
                "Initialized synthesizer with %d voices",
                len(self._synthesizer.get_voices()),
            )

    def get_info(self) -> Info:
        """Return server capabilities."""
        voices = []
        
        if self._synthesizer:
            for voice in self._synthesizer.get_voices():
                speakers = None
                if voice.num_speakers > 1 and voice.speaker_id_map:
                    speakers = [
                        {"name": name}
                        for name in voice.speaker_id_map.keys()
                    ]
                
                voices.append(
                    TtsVoice(
                        name=voice.name,
                        description=f"{voice.language} voice",
                        languages=[voice.language],
                        installed=True,
                        speakers=speakers,
                    )
                )
        else:
            voices.append(
                TtsVoice(
                    name="dummy",
                    description="Dummy voice (sine wave)",
                    languages=["en"],
                    installed=True,
                )
            )

        return Info(
            tts=[
                TtsProgram(
                    name="voicecore",
                    description="VoiceCore TTS Engine",
                    attribution=Attribution(
                        name="VoiceCore",
                        url="https://github.com/user/voicecore",
                    ),
                    installed=True,
                    version="0.1.0",
                    voices=voices,
                )
            ]
        )

    async def handle_event(self, event: Event) -> Optional[list[Event]]:
        """Handle incoming Wyoming event and return response events."""
        if Describe.is_type(event.type):
            _LOGGER.debug("Received describe request")
            return [self.get_info().event()]

        if Synthesize.is_type(event.type):
            synthesize = Synthesize.from_event(event)
            _LOGGER.info("Synthesizing: %s", synthesize.text[:50])
            
            voice_name = None
            speaker_id = 0
            if synthesize.voice:
                voice_name = synthesize.voice.name
                if synthesize.voice.speaker:
                    try:
                        speaker_id = int(synthesize.voice.speaker)
                    except ValueError:
                        speaker_id = 0
            
            return await self._synthesize(
                synthesize.text,
                voice=voice_name,
                speaker=speaker_id,
            )

        if SynthesizeStart.is_type(event.type):
            _LOGGER.debug("Streaming synthesis started")
            self._streaming_text = []
            return None

        if SynthesizeChunk.is_type(event.type):
            chunk = SynthesizeChunk.from_event(event)
            self._streaming_text.append(chunk.text)
            _LOGGER.debug("Received text chunk: %s", chunk.text[:30] if chunk.text else "")
            return None

        if SynthesizeStop.is_type(event.type):
            _LOGGER.debug("Streaming synthesis stopped")
            full_text = "".join(self._streaming_text)
            self._streaming_text = []
            events = await self._synthesize(full_text)
            events.append(SynthesizeStopped().event())
            return events

        _LOGGER.warning("Unhandled event type: %s", event.type)
        return None

    async def _synthesize(
        self,
        text: str,
        voice: Optional[str] = None,
        speaker: int = 0,
    ) -> list[Event]:
        """Synthesize text to audio events."""
        if self._synthesizer:
            try:
                audio_data, sample_rate = await self._synthesizer.synthesize(
                    text,
                    voice=voice,
                    speaker=speaker,
                    length_scale=self.length_scale,
                    noise_scale=self.noise_scale,
                    noise_w=self.noise_w,
                )
                return self._create_audio_events(audio_data, sample_rate)
            except Exception as e:
                _LOGGER.error("Synthesis failed: %s", e)
                audio_data = self._generate_sine_wave(text)
                return self._create_audio_events(audio_data, self.sample_rate)
        else:
            audio_data = self._generate_sine_wave(text)
            return self._create_audio_events(audio_data, self.sample_rate)

    def _create_audio_events(self, audio_data: bytes, sample_rate: int) -> list[Event]:
        """Create Wyoming audio events from PCM data."""
        events = [
            AudioStart(
                rate=sample_rate,
                width=self.sample_width,
                channels=self.channels,
            ).event(),
        ]

        chunk_size = 4096
        for i in range(0, len(audio_data), chunk_size):
            chunk_data = audio_data[i : i + chunk_size]
            events.append(
                AudioChunk(
                    audio=chunk_data,
                    rate=sample_rate,
                    width=self.sample_width,
                    channels=self.channels,
                ).event()
            )

        events.append(AudioStop().event())
        return events

    def _generate_sine_wave(self, text: str) -> bytes:
        """Generate a sine wave as placeholder audio."""
        duration = max(0.5, len(text) * 0.08)
        frequency = 440.0
        amplitude = 16000

        num_samples = int(self.sample_rate * duration)
        samples = []

        for i in range(num_samples):
            t = i / self.sample_rate
            envelope = min(1.0, i / (self.sample_rate * 0.01))
            fade_out_start = num_samples - int(self.sample_rate * 0.05)
            if i > fade_out_start:
                envelope *= (num_samples - i) / (num_samples - fade_out_start)
            
            value = int(amplitude * envelope * math.sin(2 * math.pi * frequency * t))
            samples.append(struct.pack("<h", max(-32768, min(32767, value))))

        return b"".join(samples)
