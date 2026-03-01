# TTS Engine

A lightweight text-to-speech engine for Home Assistant with a Windows desktop app for voice training and management.

## Components

### Engine (`/engine`)
Wyoming protocol TTS server compatible with Home Assistant's Wyoming integration. Uses Piper-format models (`voice.onnx` + `voice.onnx.json`).

### VoiceCore (`/addon`)
Home Assistant app that runs the TTS engine. Discovered via Wyoming protocol on port 10200.

### VoiceLab (`/studio`)
Windows desktop app (Tauri + React + FastAPI) for:
- **Generate**: Text-to-speech generation and playback
- **Voices**: Voice profile management, import/export
- **Dataset**: Record/upload audio, transcribe with Whisper
- **Train**: Train VITS models, export to Piper format

## Quick Start

### VoiceCore (Home Assistant)
1. Add this repository to Home Assistant Supervisor
2. Install the "VoiceCore" app
3. Configure voice settings
4. The Wyoming integration will auto-discover it

### Windows Studio
1. Run the installer from `/installer`
2. Launch VoiceLab
3. Select or train a voice
4. Generate speech

## Model Format

Compatible with Piper TTS models:
- `voice.onnx` - ONNX neural network model
- `voice.onnx.json` - Configuration (phoneme map, sample rate, speakers)

## License

MIT
