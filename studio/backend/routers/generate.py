"""TTS generation routes using voice cloning."""

import asyncio
import io
import json
import logging
import os
import time
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse, FileResponse
from pydantic import BaseModel

from models.model_manager import ModelManager, ModelType
from models.qwen_tts import QwenTTSModel

logger = logging.getLogger(__name__)
router = APIRouter()

DATA_DIR = Path(os.environ.get("TTS_DATA_DIR", "./data"))
MODELS_DIR = DATA_DIR / "models"
PROFILES_DIR = DATA_DIR / "profiles"
HISTORY_DIR = DATA_DIR / "history"
HISTORY_DIR.mkdir(parents=True, exist_ok=True)

model_manager = ModelManager(MODELS_DIR)
tts_model: Optional[QwenTTSModel] = None


class GenerateRequest(BaseModel):
    """TTS generation request."""
    text: str
    profile_id: str
    language: str = "English"
    speed: float = 1.0


class GenerationResult(BaseModel):
    """Result of a generation."""
    id: str
    profile_id: str
    profile_name: str
    text: str
    audio_file: str
    duration: float
    created_at: float


async def get_tts_model() -> Optional[QwenTTSModel]:
    """Get the active TTS model, loading if necessary."""
    global tts_model

    if tts_model is not None and tts_model.is_loaded:
        return tts_model

    active_model = model_manager.get_active_tts_model()
    if active_model is None:
        return None

    model_path = model_manager.get_model_path(active_model)
    tts_model = QwenTTSModel(model_path)
    await tts_model.load()
    return tts_model


@router.post("/generate")
async def generate(request: GenerateRequest):
    """Generate speech from text using a voice profile."""
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text is required")

    profile_dir = PROFILES_DIR / request.profile_id
    if not profile_dir.exists():
        raise HTTPException(status_code=404, detail="Voice profile not found")

    meta_path = profile_dir / "profile.json"
    if not meta_path.exists():
        raise HTTPException(status_code=404, detail="Profile metadata not found")

    with open(meta_path, "r", encoding="utf-8") as f:
        profile_meta = json.load(f)

    audio_files = sorted(profile_dir.glob("audio_*.*"))
    if not audio_files:
        raise HTTPException(status_code=400, detail="Profile has no audio samples")

    ref_audio_path = audio_files[0]
    ref_text = profile_meta.get("transcript")

    model = await get_tts_model()
    if model is None:
        logger.warning("No TTS model available, generating placeholder audio")
        model = QwenTTSModel(Path("."))

    try:
        audio_data = await model.generate(
            text=request.text,
            ref_audio_path=ref_audio_path,
            ref_text=ref_text,
            language=request.language,
            speed=request.speed,
        )
    except Exception as e:
        logger.error("Generation failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Generation failed: {e}")

    gen_id = str(uuid.uuid4())
    audio_filename = f"{gen_id}.wav"
    audio_path = HISTORY_DIR / audio_filename

    with open(audio_path, "wb") as f:
        f.write(audio_data)

    import wave
    with wave.open(str(audio_path), "rb") as wav_file:
        frames = wav_file.getnframes()
        rate = wav_file.getframerate()
        duration = frames / rate

    history_entry = {
        "id": gen_id,
        "profile_id": request.profile_id,
        "profile_name": profile_meta.get("name", "Unknown"),
        "text": request.text,
        "audio_file": audio_filename,
        "duration": duration,
        "created_at": time.time(),
        "language": request.language,
        "speed": request.speed,
    }

    history_meta_path = HISTORY_DIR / f"{gen_id}.json"
    with open(history_meta_path, "w", encoding="utf-8") as f:
        json.dump(history_entry, f, indent=2)

    return StreamingResponse(
        io.BytesIO(audio_data),
        media_type="audio/wav",
        headers={
            "Content-Disposition": f"attachment; filename={audio_filename}",
            "X-Generation-Id": gen_id,
        },
    )


@router.get("/history")
async def list_history(limit: int = 50, offset: int = 0) -> list[GenerationResult]:
    """List generation history."""
    history = []

    meta_files = sorted(HISTORY_DIR.glob("*.json"), reverse=True)

    for meta_path in meta_files[offset:offset + limit]:
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                entry = json.load(f)

            history.append(GenerationResult(
                id=entry["id"],
                profile_id=entry["profile_id"],
                profile_name=entry.get("profile_name", "Unknown"),
                text=entry["text"],
                audio_file=entry["audio_file"],
                duration=entry.get("duration", 0),
                created_at=entry["created_at"],
            ))
        except Exception as e:
            logger.warning("Could not load history entry %s: %s", meta_path, e)

    return history


@router.get("/history/{generation_id}")
async def get_history_entry(generation_id: str) -> GenerationResult:
    """Get a specific history entry."""
    meta_path = HISTORY_DIR / f"{generation_id}.json"
    if not meta_path.exists():
        raise HTTPException(status_code=404, detail="Generation not found")

    with open(meta_path, "r", encoding="utf-8") as f:
        entry = json.load(f)

    return GenerationResult(
        id=entry["id"],
        profile_id=entry["profile_id"],
        profile_name=entry.get("profile_name", "Unknown"),
        text=entry["text"],
        audio_file=entry["audio_file"],
        duration=entry.get("duration", 0),
        created_at=entry["created_at"],
    )


@router.get("/history/{generation_id}/audio")
async def get_history_audio(generation_id: str) -> FileResponse:
    """Get the audio file for a history entry."""
    audio_path = HISTORY_DIR / f"{generation_id}.wav"
    if not audio_path.exists():
        raise HTTPException(status_code=404, detail="Audio file not found")

    return FileResponse(
        audio_path,
        media_type="audio/wav",
        filename=f"{generation_id}.wav",
    )


@router.delete("/history/{generation_id}")
async def delete_history_entry(generation_id: str):
    """Delete a history entry."""
    meta_path = HISTORY_DIR / f"{generation_id}.json"
    audio_path = HISTORY_DIR / f"{generation_id}.wav"

    if not meta_path.exists():
        raise HTTPException(status_code=404, detail="Generation not found")

    meta_path.unlink()
    if audio_path.exists():
        audio_path.unlink()

    return {"id": generation_id, "status": "deleted"}


@router.post("/regenerate/{generation_id}")
async def regenerate(generation_id: str):
    """Regenerate a previous generation."""
    meta_path = HISTORY_DIR / f"{generation_id}.json"
    if not meta_path.exists():
        raise HTTPException(status_code=404, detail="Generation not found")

    with open(meta_path, "r", encoding="utf-8") as f:
        entry = json.load(f)

    return await generate(GenerateRequest(
        text=entry["text"],
        profile_id=entry["profile_id"],
        language=entry.get("language", "English"),
        speed=entry.get("speed", 1.0),
    ))
