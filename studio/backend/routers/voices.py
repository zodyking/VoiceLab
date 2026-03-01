"""Voice profile management routes for VoiceLab.

Voice profiles use reference audio for zero-shot voice cloning,
rather than trained ONNX models like Piper.
"""

import json
import logging
import os
import shutil
import time
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from pydantic import BaseModel

logger = logging.getLogger(__name__)
router = APIRouter()

DATA_DIR = Path(os.environ.get("TTS_DATA_DIR", "./data"))
PROFILES_DIR = DATA_DIR / "profiles"
PROFILES_DIR.mkdir(parents=True, exist_ok=True)


class VoiceProfile(BaseModel):
    """A voice profile for zero-shot cloning."""
    id: str
    name: str
    language: str
    description: str
    audio_file: str
    transcript: Optional[str] = None
    created_at: float
    samples_count: int = 1


class VoiceProfileCreate(BaseModel):
    """Request to create a voice profile."""
    name: str
    language: str = "en"
    description: str = ""
    transcript: Optional[str] = None


class VoiceProfileUpdate(BaseModel):
    """Request to update a voice profile."""
    name: Optional[str] = None
    language: Optional[str] = None
    description: Optional[str] = None
    transcript: Optional[str] = None


def load_profile_metadata(profile_id: str) -> Optional[dict]:
    """Load profile metadata from disk."""
    profile_dir = PROFILES_DIR / profile_id
    meta_path = profile_dir / "profile.json"
    if not meta_path.exists():
        return None
    with open(meta_path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_profile_metadata(profile_id: str, metadata: dict):
    """Save profile metadata to disk."""
    profile_dir = PROFILES_DIR / profile_id
    profile_dir.mkdir(parents=True, exist_ok=True)
    meta_path = profile_dir / "profile.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)


@router.get("")
async def list_profiles() -> list[VoiceProfile]:
    """List all voice profiles."""
    profiles = []

    for profile_dir in PROFILES_DIR.iterdir():
        if not profile_dir.is_dir():
            continue

        meta = load_profile_metadata(profile_dir.name)
        if meta is None:
            continue

        audio_files = list(profile_dir.glob("audio_*.*"))
        samples_count = len(audio_files)
        audio_file = audio_files[0].name if audio_files else ""

        profiles.append(VoiceProfile(
            id=profile_dir.name,
            name=meta.get("name", "Unknown"),
            language=meta.get("language", "en"),
            description=meta.get("description", ""),
            audio_file=audio_file,
            transcript=meta.get("transcript"),
            created_at=meta.get("created_at", 0),
            samples_count=samples_count,
        ))

    return sorted(profiles, key=lambda p: p.created_at, reverse=True)


@router.get("/{profile_id}")
async def get_profile(profile_id: str) -> VoiceProfile:
    """Get a voice profile by ID."""
    profile_dir = PROFILES_DIR / profile_id
    if not profile_dir.exists():
        raise HTTPException(status_code=404, detail="Profile not found")

    meta = load_profile_metadata(profile_id)
    if meta is None:
        raise HTTPException(status_code=404, detail="Profile metadata not found")

    audio_files = list(profile_dir.glob("audio_*.*"))
    samples_count = len(audio_files)
    audio_file = audio_files[0].name if audio_files else ""

    return VoiceProfile(
        id=profile_id,
        name=meta.get("name", "Unknown"),
        language=meta.get("language", "en"),
        description=meta.get("description", ""),
        audio_file=audio_file,
        transcript=meta.get("transcript"),
        created_at=meta.get("created_at", 0),
        samples_count=samples_count,
    )


@router.post("")
async def create_profile(
    name: str = Form(...),
    language: str = Form("en"),
    description: str = Form(""),
    transcript: Optional[str] = Form(None),
    audio: UploadFile = File(...),
) -> VoiceProfile:
    """Create a new voice profile from audio."""
    profile_id = str(uuid.uuid4())
    profile_dir = PROFILES_DIR / profile_id
    profile_dir.mkdir(parents=True, exist_ok=True)

    ext = Path(audio.filename).suffix.lower() if audio.filename else ".wav"
    audio_filename = f"audio_0{ext}"
    audio_path = profile_dir / audio_filename

    content = await audio.read()
    with open(audio_path, "wb") as f:
        f.write(content)

    metadata = {
        "name": name,
        "language": language,
        "description": description,
        "transcript": transcript,
        "created_at": time.time(),
    }
    save_profile_metadata(profile_id, metadata)

    return VoiceProfile(
        id=profile_id,
        name=name,
        language=language,
        description=description,
        audio_file=audio_filename,
        transcript=transcript,
        created_at=metadata["created_at"],
        samples_count=1,
    )


@router.post("/{profile_id}/samples")
async def add_sample(
    profile_id: str,
    audio: UploadFile = File(...),
    transcript: Optional[str] = Form(None),
) -> VoiceProfile:
    """Add another audio sample to an existing profile."""
    profile_dir = PROFILES_DIR / profile_id
    if not profile_dir.exists():
        raise HTTPException(status_code=404, detail="Profile not found")

    existing_samples = list(profile_dir.glob("audio_*.*"))
    sample_index = len(existing_samples)

    ext = Path(audio.filename).suffix.lower() if audio.filename else ".wav"
    audio_filename = f"audio_{sample_index}{ext}"
    audio_path = profile_dir / audio_filename

    content = await audio.read()
    with open(audio_path, "wb") as f:
        f.write(content)

    return await get_profile(profile_id)


@router.patch("/{profile_id}")
async def update_profile(
    profile_id: str,
    update: VoiceProfileUpdate,
) -> VoiceProfile:
    """Update a voice profile's metadata."""
    profile_dir = PROFILES_DIR / profile_id
    if not profile_dir.exists():
        raise HTTPException(status_code=404, detail="Profile not found")

    meta = load_profile_metadata(profile_id)
    if meta is None:
        raise HTTPException(status_code=404, detail="Profile metadata not found")

    if update.name is not None:
        meta["name"] = update.name
    if update.language is not None:
        meta["language"] = update.language
    if update.description is not None:
        meta["description"] = update.description
    if update.transcript is not None:
        meta["transcript"] = update.transcript

    save_profile_metadata(profile_id, meta)

    return await get_profile(profile_id)


@router.delete("/{profile_id}")
async def delete_profile(profile_id: str):
    """Delete a voice profile."""
    profile_dir = PROFILES_DIR / profile_id
    if not profile_dir.exists():
        raise HTTPException(status_code=404, detail="Profile not found")

    shutil.rmtree(profile_dir)
    return {"id": profile_id, "status": "deleted"}


@router.get("/{profile_id}/audio")
async def get_profile_audio(profile_id: str, sample_index: int = 0) -> FileResponse:
    """Get the reference audio for a voice profile."""
    profile_dir = PROFILES_DIR / profile_id
    if not profile_dir.exists():
        raise HTTPException(status_code=404, detail="Profile not found")

    audio_files = sorted(profile_dir.glob("audio_*.*"))
    if sample_index >= len(audio_files):
        raise HTTPException(status_code=404, detail="Audio sample not found")

    audio_path = audio_files[sample_index]
    return FileResponse(
        audio_path,
        media_type="audio/wav",
        filename=audio_path.name,
    )


@router.post("/from-recording/{recording_id}")
async def create_profile_from_recording(
    recording_id: str,
    name: str = Form(...),
    language: str = Form("en"),
    description: str = Form(""),
    transcript: Optional[str] = Form(None),
) -> VoiceProfile:
    """Create a voice profile from an existing recording."""
    recordings_dir = DATA_DIR / "recordings"

    source_path = None
    for ext in [".wav", ".mp3", ".flac", ".ogg", ".m4a"]:
        path = recordings_dir / f"{recording_id}{ext}"
        if path.exists():
            source_path = path
            break

    if source_path is None:
        raise HTTPException(status_code=404, detail="Recording not found")

    profile_id = str(uuid.uuid4())
    profile_dir = PROFILES_DIR / profile_id
    profile_dir.mkdir(parents=True, exist_ok=True)

    audio_filename = f"audio_0{source_path.suffix}"
    audio_path = profile_dir / audio_filename
    shutil.copy(source_path, audio_path)

    metadata = {
        "name": name,
        "language": language,
        "description": description,
        "transcript": transcript,
        "created_at": time.time(),
    }
    save_profile_metadata(profile_id, metadata)

    return VoiceProfile(
        id=profile_id,
        name=name,
        language=language,
        description=description,
        audio_file=audio_filename,
        transcript=transcript,
        created_at=metadata["created_at"],
        samples_count=1,
    )
