# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec file for VoiceLab backend."""

import sys
from pathlib import Path

block_cipher = None

# Get the backend directory
backend_dir = Path(SPECPATH)

# Collect all Python files
datas = []

# Add routers and models packages
for subdir in ['routers', 'models']:
    subdir_path = backend_dir / subdir
    if subdir_path.exists():
        for py_file in subdir_path.glob('*.py'):
            datas.append((str(py_file), subdir))

a = Analysis(
    ['main.py'],
    pathex=[str(backend_dir)],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'uvicorn.logging',
        'uvicorn.loops',
        'uvicorn.loops.auto',
        'uvicorn.protocols',
        'uvicorn.protocols.http',
        'uvicorn.protocols.http.auto',
        'uvicorn.protocols.websockets',
        'uvicorn.protocols.websockets.auto',
        'uvicorn.lifespan',
        'uvicorn.lifespan.on',
        'fastapi',
        'fastapi.middleware',
        'fastapi.middleware.cors',
        'starlette',
        'starlette.routing',
        'starlette.middleware',
        'pydantic',
        'pydantic_core',
        'multipart',
        'python_multipart',
        'aiofiles',
        'aiohttp',
        'httpx',
        'numpy',
        'sounddevice',
        'soundfile',
        'huggingface_hub',
        'routers',
        'routers.voices',
        'routers.generate',
        'routers.audio',
        'routers.models',
        'routers.training',
        'routers.datasets',
        'models',
        'models.model_manager',
        'models.qwen_tts',
        'models.whisper_transcriber',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter',
        'matplotlib',
        'PIL',
        'cv2',
        'scipy.spatial.cKDTree',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='voicelab-backend',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # Keep console for debugging, set to False for production
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
