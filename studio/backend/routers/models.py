"""Model management routes for VoiceLab."""

import asyncio
import logging
import os
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel

from models.model_manager import ModelManager, ModelType, ModelInfo, AVAILABLE_MODELS

logger = logging.getLogger(__name__)
router = APIRouter()

DATA_DIR = Path(os.environ.get("TTS_DATA_DIR", "./data"))
MODELS_DIR = DATA_DIR / "models"

model_manager = ModelManager(MODELS_DIR)


class ModelDownloadRequest(BaseModel):
    model_id: str


class ModelDownloadResponse(BaseModel):
    model_id: str
    status: str
    progress: Optional[float] = None


class ModelListResponse(BaseModel):
    id: str
    name: str
    type: str
    size_mb: int
    description: str
    installed: bool


@router.get("")
async def list_models() -> list[ModelListResponse]:
    """List all available models."""
    models = model_manager.list_available_models()
    return [
        ModelListResponse(
            id=m.id,
            name=m.name,
            type=m.type.value,
            size_mb=m.size_mb,
            description=m.description,
            installed=m.installed,
        )
        for m in models
    ]


@router.get("/installed")
async def list_installed_models(model_type: Optional[str] = None) -> list[ModelListResponse]:
    """List installed models."""
    mt = ModelType(model_type) if model_type else None
    models = model_manager.list_installed_models(mt)
    return [
        ModelListResponse(
            id=m.id,
            name=m.name,
            type=m.type.value,
            size_mb=m.size_mb,
            description=m.description,
            installed=True,
        )
        for m in models
    ]


@router.get("/active/tts")
async def get_active_tts_model():
    """Get the currently active TTS model."""
    model_id = model_manager.get_active_tts_model()
    if not model_id:
        return {"model_id": None, "status": "no_model"}
    return {"model_id": model_id, "status": "active"}


@router.get("/active/whisper")
async def get_active_whisper_model():
    """Get the currently active Whisper model."""
    model_id = model_manager.get_active_whisper_model()
    if not model_id:
        return {"model_id": None, "status": "no_model"}
    return {"model_id": model_id, "status": "active"}


@router.get("/{model_id}")
async def get_model(model_id: str) -> ModelListResponse:
    """Get model details."""
    if model_id not in AVAILABLE_MODELS:
        raise HTTPException(status_code=404, detail="Model not found")

    m = AVAILABLE_MODELS[model_id]
    m.installed = model_manager.is_model_installed(model_id)

    return ModelListResponse(
        id=m.id,
        name=m.name,
        type=m.type.value,
        size_mb=m.size_mb,
        description=m.description,
        installed=m.installed,
    )


@router.get("/{model_id}/progress")
async def get_download_progress(model_id: str) -> ModelDownloadResponse:
    """Get download progress for a model."""
    progress = model_manager.get_download_progress(model_id)

    if progress is None:
        if model_manager.is_model_installed(model_id):
            return ModelDownloadResponse(
                model_id=model_id,
                status="installed",
                progress=100.0,
            )
        return ModelDownloadResponse(
            model_id=model_id,
            status="not_started",
            progress=0.0,
        )

    return ModelDownloadResponse(
        model_id=model_id,
        status="downloading",
        progress=progress,
    )


download_tasks: dict[str, asyncio.Task] = {}


@router.post("/{model_id}/download")
async def download_model(
    model_id: str,
    background_tasks: BackgroundTasks,
) -> ModelDownloadResponse:
    """Start downloading a model."""
    if model_id not in AVAILABLE_MODELS:
        raise HTTPException(status_code=404, detail="Model not found")

    if model_manager.is_model_installed(model_id):
        return ModelDownloadResponse(
            model_id=model_id,
            status="installed",
            progress=100.0,
        )

    if model_id in download_tasks and not download_tasks[model_id].done():
        progress = model_manager.get_download_progress(model_id) or 0.0
        return ModelDownloadResponse(
            model_id=model_id,
            status="downloading",
            progress=progress,
        )

    async def download_task():
        try:
            await model_manager.download_model(model_id)
        except Exception as e:
            logger.error("Download failed for %s: %s", model_id, e)

    task = asyncio.create_task(download_task())
    download_tasks[model_id] = task

    return ModelDownloadResponse(
        model_id=model_id,
        status="downloading",
        progress=0.0,
    )


@router.delete("/{model_id}")
async def delete_model(model_id: str):
    """Delete an installed model."""
    if model_id not in AVAILABLE_MODELS:
        raise HTTPException(status_code=404, detail="Model not found")

    success = await model_manager.delete_model(model_id)
    if not success:
        raise HTTPException(status_code=404, detail="Model not installed")

    return {"model_id": model_id, "status": "deleted"}
