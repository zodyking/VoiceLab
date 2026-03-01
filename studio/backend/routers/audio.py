"""Audio recording and capture routes for VoiceLab."""

import asyncio
import io
import logging
import os
import time
import wave
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from pydantic import BaseModel

logger = logging.getLogger(__name__)
router = APIRouter()

DATA_DIR = Path(os.environ.get("TTS_DATA_DIR", "./data"))
RECORDINGS_DIR = DATA_DIR / "recordings"
RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)


class RecordingInfo(BaseModel):
    id: str
    filename: str
    duration: float
    sample_rate: int
    created_at: float
    transcript: Optional[str] = None


class RecordingSession:
    """Manages a recording session."""

    def __init__(self, recording_id: str, source: str = "microphone"):
        self.id = recording_id
        self.source = source
        self.is_recording = False
        self.audio_data: list[bytes] = []
        self.sample_rate = 44100
        self.channels = 1
        self._task: Optional[asyncio.Task] = None

    async def start_microphone(self):
        """Start recording from microphone."""
        self.is_recording = True
        self.audio_data = []

        def _record():
            try:
                import sounddevice as sd
                import numpy as np

                def callback(indata, frames, time_info, status):
                    if self.is_recording:
                        self.audio_data.append(indata.copy().tobytes())

                with sd.InputStream(
                    samplerate=self.sample_rate,
                    channels=self.channels,
                    dtype="int16",
                    callback=callback,
                ):
                    while self.is_recording:
                        sd.sleep(100)

            except ImportError:
                logger.warning("sounddevice not available")
            except Exception as e:
                logger.error("Recording error: %s", e)

        self._task = asyncio.create_task(
            asyncio.get_event_loop().run_in_executor(None, _record)
        )

    async def start_system_audio(self):
        """Start recording system audio (loopback)."""
        self.is_recording = True
        self.audio_data = []

        def _record_system():
            try:
                import soundcard as sc
                import numpy as np

                speaker = sc.default_speaker()
                mic = sc.get_microphone(
                    id=str(speaker.name),
                    include_loopback=True,
                )

                with mic.recorder(samplerate=self.sample_rate) as recorder:
                    while self.is_recording:
                        data = recorder.record(numframes=4410)
                        mono = data[:, 0] if data.ndim > 1 else data
                        audio_int16 = (mono * 32767).astype(np.int16)
                        self.audio_data.append(audio_int16.tobytes())

            except ImportError:
                logger.warning("soundcard not available for system audio capture")
            except Exception as e:
                logger.error("System audio recording error: %s", e)

        self._task = asyncio.create_task(
            asyncio.get_event_loop().run_in_executor(None, _record_system)
        )

    def stop(self) -> bytes:
        """Stop recording and return audio data."""
        self.is_recording = False
        if self._task:
            self._task.cancel()

        if not self.audio_data:
            return b""

        pcm_data = b"".join(self.audio_data)

        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, "wb") as wav_file:
            wav_file.setnchannels(self.channels)
            wav_file.setsampwidth(2)
            wav_file.setframerate(self.sample_rate)
            wav_file.writeframes(pcm_data)

        wav_buffer.seek(0)
        return wav_buffer.read()


active_sessions: dict[str, RecordingSession] = {}


class StartRecordingRequest(BaseModel):
    source: str = "microphone"


class StartRecordingResponse(BaseModel):
    session_id: str
    status: str


@router.post("/record/start")
async def start_recording(request: StartRecordingRequest) -> StartRecordingResponse:
    """Start a new recording session."""
    session_id = str(uuid.uuid4())
    session = RecordingSession(session_id, request.source)
    active_sessions[session_id] = session

    if request.source == "system":
        await session.start_system_audio()
    else:
        await session.start_microphone()

    return StartRecordingResponse(session_id=session_id, status="recording")


@router.post("/record/stop/{session_id}")
async def stop_recording(session_id: str) -> RecordingInfo:
    """Stop a recording session and save the audio."""
    if session_id not in active_sessions:
        raise HTTPException(status_code=404, detail="Recording session not found")

    session = active_sessions[session_id]
    audio_data = session.stop()
    del active_sessions[session_id]

    if not audio_data:
        raise HTTPException(status_code=400, detail="No audio data recorded")

    filename = f"{session_id}.wav"
    filepath = RECORDINGS_DIR / filename

    with open(filepath, "wb") as f:
        f.write(audio_data)

    with wave.open(str(filepath), "rb") as wav_file:
        frames = wav_file.getnframes()
        rate = wav_file.getframerate()
        duration = frames / rate

    return RecordingInfo(
        id=session_id,
        filename=filename,
        duration=duration,
        sample_rate=session.sample_rate,
        created_at=time.time(),
    )


@router.post("/upload")
async def upload_audio(
    file: UploadFile = File(...),
    name: Optional[str] = Form(None),
) -> RecordingInfo:
    """Upload an audio file."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    ext = Path(file.filename).suffix.lower()
    if ext not in [".wav", ".mp3", ".flac", ".ogg", ".m4a"]:
        raise HTTPException(status_code=400, detail="Unsupported audio format")

    recording_id = str(uuid.uuid4())
    filename = f"{recording_id}{ext}"
    filepath = RECORDINGS_DIR / filename

    content = await file.read()
    with open(filepath, "wb") as f:
        f.write(content)

    duration = 0.0
    sample_rate = 44100

    try:
        import librosa
        y, sr = librosa.load(str(filepath), sr=None)
        duration = len(y) / sr
        sample_rate = sr
    except Exception as e:
        logger.warning("Could not get audio info: %s", e)

    return RecordingInfo(
        id=recording_id,
        filename=filename,
        duration=duration,
        sample_rate=sample_rate,
        created_at=time.time(),
    )


@router.get("/recordings")
async def list_recordings() -> list[RecordingInfo]:
    """List all recordings."""
    recordings = []

    for filepath in RECORDINGS_DIR.glob("*.wav"):
        try:
            with wave.open(str(filepath), "rb") as wav_file:
                frames = wav_file.getnframes()
                rate = wav_file.getframerate()
                duration = frames / rate

            stat = filepath.stat()

            recordings.append(RecordingInfo(
                id=filepath.stem,
                filename=filepath.name,
                duration=duration,
                sample_rate=rate,
                created_at=stat.st_mtime,
            ))
        except Exception as e:
            logger.warning("Could not read recording %s: %s", filepath, e)

    return sorted(recordings, key=lambda r: r.created_at, reverse=True)


@router.get("/recordings/{recording_id}")
async def get_recording(recording_id: str) -> FileResponse:
    """Get a recording file."""
    for ext in [".wav", ".mp3", ".flac", ".ogg", ".m4a"]:
        filepath = RECORDINGS_DIR / f"{recording_id}{ext}"
        if filepath.exists():
            return FileResponse(
                filepath,
                media_type="audio/wav",
                filename=filepath.name,
            )

    raise HTTPException(status_code=404, detail="Recording not found")


@router.delete("/recordings/{recording_id}")
async def delete_recording(recording_id: str):
    """Delete a recording."""
    for ext in [".wav", ".mp3", ".flac", ".ogg", ".m4a"]:
        filepath = RECORDINGS_DIR / f"{recording_id}{ext}"
        if filepath.exists():
            filepath.unlink()
            return {"id": recording_id, "status": "deleted"}

    raise HTTPException(status_code=404, detail="Recording not found")


@router.get("/devices")
async def list_audio_devices():
    """List available audio devices."""
    devices = {"input": [], "output": []}

    try:
        import sounddevice as sd

        for i, dev in enumerate(sd.query_devices()):
            device_info = {
                "id": i,
                "name": dev["name"],
                "channels": dev["max_input_channels"] if dev["max_input_channels"] > 0 else dev["max_output_channels"],
            }
            if dev["max_input_channels"] > 0:
                devices["input"].append(device_info)
            if dev["max_output_channels"] > 0:
                devices["output"].append(device_info)

    except ImportError:
        logger.warning("sounddevice not available")
    except Exception as e:
        logger.error("Could not list audio devices: %s", e)

    return devices
