"""Training pipeline routes."""

import asyncio
import json
import logging
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel

logger = logging.getLogger(__name__)
router = APIRouter()

DATA_DIR = Path(os.environ.get("TTS_DATA_DIR", "./data"))
TRAINING_DIR = DATA_DIR / "training"

training_jobs: dict[str, dict] = {}


class TrainingConfig(BaseModel):
    """Training configuration."""
    dataset_id: str
    voice_name: str
    epochs: int = 100
    batch_size: int = 8
    learning_rate: float = 0.0001
    checkpoint_interval: int = 10


class TrainingJob(BaseModel):
    """Training job status."""
    id: str
    dataset_id: str
    voice_name: str
    status: str
    progress: float = 0.0
    current_epoch: int = 0
    total_epochs: int = 0
    created_at: str
    completed_at: Optional[str] = None
    output_voice: Optional[str] = None
    error: Optional[str] = None


@router.get("/jobs")
async def list_jobs() -> list[TrainingJob]:
    """List all training jobs."""
    return [TrainingJob(**job) for job in training_jobs.values()]


@router.get("/jobs/{job_id}")
async def get_job(job_id: str) -> TrainingJob:
    """Get training job status."""
    if job_id not in training_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return TrainingJob(**training_jobs[job_id])


@router.post("/start")
async def start_training(
    config: TrainingConfig,
    background_tasks: BackgroundTasks,
) -> TrainingJob:
    """Start a new training job."""
    try:
        import torch
    except ImportError:
        raise HTTPException(
            status_code=501,
            detail="PyTorch not installed. Install training dependencies.",
        )
    
    dataset_path = DATA_DIR / "datasets" / config.dataset_id
    if not dataset_path.exists():
        raise HTTPException(status_code=404, detail="Dataset not found")
    
    job_id = str(uuid.uuid4())
    
    TRAINING_DIR.mkdir(parents=True, exist_ok=True)
    job_dir = TRAINING_DIR / job_id
    job_dir.mkdir()
    
    job = {
        "id": job_id,
        "dataset_id": config.dataset_id,
        "voice_name": config.voice_name,
        "status": "pending",
        "progress": 0.0,
        "current_epoch": 0,
        "total_epochs": config.epochs,
        "created_at": datetime.utcnow().isoformat(),
        "completed_at": None,
        "output_voice": None,
        "error": None,
    }
    
    training_jobs[job_id] = job
    
    job_config = config.model_dump()
    job_config["job_id"] = job_id
    with open(job_dir / "config.json", "w") as f:
        json.dump(job_config, f, indent=2)
    
    background_tasks.add_task(run_training, job_id, config)
    
    return TrainingJob(**job)


async def run_training(job_id: str, config: TrainingConfig):
    """Run the training job (placeholder)."""
    job = training_jobs.get(job_id)
    if not job:
        return
    
    job["status"] = "running"
    
    try:
        for epoch in range(config.epochs):
            job["current_epoch"] = epoch + 1
            job["progress"] = (epoch + 1) / config.epochs * 100
            
            await asyncio.sleep(0.5)
            
            if job["status"] == "cancelled":
                break
        
        if job["status"] != "cancelled":
            job["status"] = "completed"
            job["completed_at"] = datetime.utcnow().isoformat()
            job["output_voice"] = config.voice_name
            
    except Exception as e:
        logger.error("Training failed for job %s: %s", job_id, e)
        job["status"] = "failed"
        job["error"] = str(e)


@router.post("/jobs/{job_id}/cancel")
async def cancel_job(job_id: str):
    """Cancel a training job."""
    if job_id not in training_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = training_jobs[job_id]
    if job["status"] not in ("pending", "running"):
        raise HTTPException(status_code=400, detail="Job cannot be cancelled")
    
    job["status"] = "cancelled"
    return TrainingJob(**job)


@router.delete("/jobs/{job_id}")
async def delete_job(job_id: str):
    """Delete a training job."""
    if job_id not in training_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    del training_jobs[job_id]
    
    job_dir = TRAINING_DIR / job_id
    if job_dir.exists():
        import shutil
        shutil.rmtree(job_dir)
    
    return {"id": job_id, "status": "deleted"}


@router.get("/status")
async def get_training_status():
    """Get training system status."""
    gpu_available = False
    gpu_name = None
    
    try:
        import torch
        gpu_available = torch.cuda.is_available()
        if gpu_available:
            gpu_name = torch.cuda.get_device_name(0)
    except ImportError:
        pass
    
    return {
        "pytorch_installed": True,
        "gpu_available": gpu_available,
        "gpu_name": gpu_name,
        "active_jobs": sum(1 for j in training_jobs.values() if j["status"] == "running"),
    }
