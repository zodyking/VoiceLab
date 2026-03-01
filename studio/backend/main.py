"""FastAPI backend for VoiceLab - Voice cloning studio."""

import asyncio
import logging
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

sys.path.insert(0, str(Path(__file__).parent))

from routers import voices, generate, audio, models

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATA_DIR = Path(os.environ.get("TTS_DATA_DIR", "./data"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "profiles").mkdir(exist_ok=True)
    (DATA_DIR / "recordings").mkdir(exist_ok=True)
    (DATA_DIR / "models").mkdir(exist_ok=True)
    (DATA_DIR / "history").mkdir(exist_ok=True)
    (DATA_DIR / "cache").mkdir(exist_ok=True)

    logger.info("VoiceLab backend started")
    logger.info("Data directory: %s", DATA_DIR.absolute())

    yield

    logger.info("VoiceLab backend shutdown")


app = FastAPI(
    title="VoiceLab",
    description="Backend API for VoiceLab - Voice cloning studio",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(voices.router, prefix="/api/profiles", tags=["profiles"])
app.include_router(generate.router, prefix="/api", tags=["generate"])
app.include_router(audio.router, prefix="/api/audio", tags=["audio"])
app.include_router(models.router, prefix="/api/models", tags=["models"])


@app.get("/api/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "version": "0.1.0"}


@app.get("/api/config")
async def get_config():
    """Get backend configuration."""
    return {
        "data_dir": str(DATA_DIR.absolute()),
        "version": "0.1.0",
    }


@app.get("/api/status")
async def get_status():
    """Get system status including model availability."""
    from models.model_manager import ModelManager, ModelType

    model_manager = ModelManager(DATA_DIR / "models")

    tts_models = model_manager.list_installed_models(ModelType.TTS)
    whisper_models = model_manager.list_installed_models(ModelType.WHISPER)

    return {
        "tts_ready": len(tts_models) > 0,
        "whisper_ready": len(whisper_models) > 0,
        "active_tts_model": model_manager.get_active_tts_model(),
        "active_whisper_model": model_manager.get_active_whisper_model(),
    }


def run():
    """Run the backend server."""
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )


if __name__ == "__main__":
    run()
