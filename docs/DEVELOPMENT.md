# Development Guide

## Project Structure

```
TTS-Engine/
├── engine/                 # Inference runtime + Wyoming server
│   ├── server/            # Wyoming protocol TTS server (Python)
│   ├── models/            # Model packaging utilities
│   └── pyproject.toml     # Python dependencies
├── addon/                  # Home Assistant add-on
│   ├── config.yaml        # Add-on configuration
│   ├── Dockerfile         # Container definition
│   └── run.sh             # Startup script
├── studio/                 # Windows desktop app
│   ├── app/               # React frontend
│   ├── tauri/             # Tauri (Rust) shell
│   ├── backend/           # FastAPI backend
│   ├── trainer/           # Training pipeline
│   └── providers/         # Optional heavy components
├── installer/              # Windows installer
└── docs/                   # Documentation
```

## Setting Up Development Environment

### Prerequisites

- Python 3.10+
- Node.js 18+
- Rust 1.70+ (for Tauri)
- Docker (for add-on testing)

### Engine Development

```bash
cd engine
python -m venv venv
venv\Scripts\activate  # Windows
pip install -e ".[dev]"

# Run server
python -m server.main --debug
```

### Studio Frontend

```bash
cd studio/app
npm install
npm run dev
```

### Studio Backend

```bash
cd studio/backend
python -m venv venv
venv\Scripts\activate
pip install -e ".[dev]"

# Run backend
python main.py
```

### Tauri Desktop App

```bash
cd studio/tauri
cargo tauri dev
```

### Add-on Testing

```bash
cd addon
docker build -t voicecore-addon .
docker run -p 10200:10200 -p 5000:5000 -v ./data:/data voicecore-addon
```

## Architecture

### Wyoming Protocol Flow

```
Home Assistant → Wyoming Integration → TCP 10200 → TTS Server → Piper → Audio
```

### Studio Architecture

```
React UI → FastAPI Backend → TTS Server (local or remote)
              ↓
         Dataset Manager
              ↓
         Training Pipeline
              ↓
         ONNX Export
```

## Testing

### Engine Tests

```bash
cd engine
pytest
```

### Backend Tests

```bash
cd studio/backend
pytest
```

### Frontend Tests

```bash
cd studio/app
npm test
```

## Code Style

- Python: black, ruff
- TypeScript: prettier, eslint
- Rust: cargo fmt, clippy

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with tests
4. Submit a pull request

## Release Process

1. Update version in all `pyproject.toml`, `package.json`, `Cargo.toml`
2. Update CHANGELOG.md
3. Build and test all components
4. Create GitHub release with built artifacts
