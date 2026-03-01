"""Dataset management routes."""

import json
import logging
import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel

logger = logging.getLogger(__name__)
router = APIRouter()

DATA_DIR = Path(os.environ.get("TTS_DATA_DIR", "./data"))
DATASETS_DIR = DATA_DIR / "datasets"


class Sample(BaseModel):
    """Audio sample in a dataset."""
    id: str
    filename: str
    duration: float = 0.0
    transcript: str = ""
    transcribed: bool = False


class Dataset(BaseModel):
    """Training dataset."""
    id: str
    name: str
    samples: list[Sample]
    created_at: str
    language: str = "en"


class DatasetCreate(BaseModel):
    """Dataset creation request."""
    name: str
    language: str = "en"


class TranscriptUpdate(BaseModel):
    """Transcript update request."""
    transcript: str


def load_dataset(dataset_id: str) -> dict:
    """Load dataset metadata from disk."""
    meta_path = DATASETS_DIR / dataset_id / "metadata.json"
    if not meta_path.exists():
        raise HTTPException(status_code=404, detail="Dataset not found")
    
    with open(meta_path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_dataset(dataset_id: str, data: dict):
    """Save dataset metadata to disk."""
    meta_path = DATASETS_DIR / dataset_id / "metadata.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


@router.get("")
async def list_datasets() -> list[Dataset]:
    """List all datasets."""
    datasets = []
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    
    for dataset_dir in DATASETS_DIR.iterdir():
        if not dataset_dir.is_dir():
            continue
        
        meta_path = dataset_dir / "metadata.json"
        if not meta_path.exists():
            continue
        
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            datasets.append(Dataset(
                id=data["id"],
                name=data["name"],
                samples=[Sample(**s) for s in data.get("samples", [])],
                created_at=data.get("created_at", ""),
                language=data.get("language", "en"),
            ))
        except Exception as e:
            logger.warning("Failed to load dataset %s: %s", dataset_dir.name, e)
    
    return datasets


@router.post("")
async def create_dataset(request: DatasetCreate) -> Dataset:
    """Create a new dataset."""
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    
    dataset_id = str(uuid.uuid4())
    dataset_dir = DATASETS_DIR / dataset_id
    dataset_dir.mkdir()
    (dataset_dir / "audio").mkdir()
    
    data = {
        "id": dataset_id,
        "name": request.name,
        "samples": [],
        "created_at": datetime.utcnow().isoformat(),
        "language": request.language,
    }
    
    save_dataset(dataset_id, data)
    
    return Dataset(
        id=dataset_id,
        name=request.name,
        samples=[],
        created_at=data["created_at"],
        language=request.language,
    )


@router.get("/{dataset_id}")
async def get_dataset(dataset_id: str) -> Dataset:
    """Get dataset details."""
    data = load_dataset(dataset_id)
    return Dataset(
        id=data["id"],
        name=data["name"],
        samples=[Sample(**s) for s in data.get("samples", [])],
        created_at=data.get("created_at", ""),
        language=data.get("language", "en"),
    )


@router.delete("/{dataset_id}")
async def delete_dataset(dataset_id: str):
    """Delete a dataset."""
    dataset_dir = DATASETS_DIR / dataset_id
    if not dataset_dir.exists():
        raise HTTPException(status_code=404, detail="Dataset not found")
    
    shutil.rmtree(dataset_dir)
    return {"id": dataset_id, "status": "deleted"}


@router.post("/{dataset_id}/samples")
async def add_sample(
    dataset_id: str,
    audio: UploadFile = File(...),
    transcript: str = Form(""),
):
    """Add an audio sample to a dataset."""
    data = load_dataset(dataset_id)
    dataset_dir = DATASETS_DIR / dataset_id
    audio_dir = dataset_dir / "audio"
    audio_dir.mkdir(exist_ok=True)
    
    sample_id = str(uuid.uuid4())
    ext = Path(audio.filename).suffix if audio.filename else ".wav"
    filename = f"{sample_id}{ext}"
    
    audio_content = await audio.read()
    audio_path = audio_dir / filename
    with open(audio_path, "wb") as f:
        f.write(audio_content)
    
    sample = {
        "id": sample_id,
        "filename": filename,
        "duration": 0.0,
        "transcript": transcript,
        "transcribed": bool(transcript),
    }
    
    data["samples"].append(sample)
    save_dataset(dataset_id, data)
    
    return Sample(**sample)


@router.delete("/{dataset_id}/samples/{sample_id}")
async def delete_sample(dataset_id: str, sample_id: str):
    """Delete a sample from a dataset."""
    data = load_dataset(dataset_id)
    dataset_dir = DATASETS_DIR / dataset_id
    
    sample = None
    for i, s in enumerate(data["samples"]):
        if s["id"] == sample_id:
            sample = data["samples"].pop(i)
            break
    
    if not sample:
        raise HTTPException(status_code=404, detail="Sample not found")
    
    audio_path = dataset_dir / "audio" / sample["filename"]
    if audio_path.exists():
        audio_path.unlink()
    
    save_dataset(dataset_id, data)
    return {"id": sample_id, "status": "deleted"}


@router.put("/{dataset_id}/samples/{sample_id}/transcript")
async def update_transcript(
    dataset_id: str,
    sample_id: str,
    request: TranscriptUpdate,
):
    """Update a sample's transcript."""
    data = load_dataset(dataset_id)
    
    for sample in data["samples"]:
        if sample["id"] == sample_id:
            sample["transcript"] = request.transcript
            sample["transcribed"] = bool(request.transcript)
            save_dataset(dataset_id, data)
            return Sample(**sample)
    
    raise HTTPException(status_code=404, detail="Sample not found")


@router.post("/{dataset_id}/transcribe")
async def transcribe_dataset(dataset_id: str):
    """Transcribe all untranscribed samples using Whisper."""
    try:
        import whisper
    except ImportError:
        raise HTTPException(
            status_code=501,
            detail="Whisper not installed. Install with: pip install openai-whisper",
        )
    
    data = load_dataset(dataset_id)
    dataset_dir = DATASETS_DIR / dataset_id
    
    model = whisper.load_model("base")
    
    transcribed = 0
    for sample in data["samples"]:
        if sample["transcribed"]:
            continue
        
        audio_path = dataset_dir / "audio" / sample["filename"]
        if not audio_path.exists():
            continue
        
        try:
            result = model.transcribe(str(audio_path))
            sample["transcript"] = result["text"].strip()
            sample["transcribed"] = True
            transcribed += 1
        except Exception as e:
            logger.warning("Failed to transcribe %s: %s", sample["filename"], e)
    
    save_dataset(dataset_id, data)
    
    return {"transcribed": transcribed, "total": len(data["samples"])}
