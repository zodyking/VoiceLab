# TTS Engine - Server

Wyoming protocol TTS server for Home Assistant integration.

## Features

- Wyoming protocol over TCP (port 10200)
- Piper-compatible model format (`voice.onnx` + `voice.onnx.json`)
- Streaming audio output
- Low memory footprint

## Installation

```bash
pip install -e .
```

## Usage

```bash
# Start server with default settings
tts-engine

# Custom port and voice
tts-engine --port 10200 --voice en_US-lessac-medium

# Debug mode
tts-engine --debug
```

## Wyoming Protocol

The server implements the Wyoming TTS protocol:

### Events Handled

| Event | Description |
|-------|-------------|
| `describe` | Returns server info and available voices |
| `synthesize` | Single-shot text synthesis |
| `synthesize-start` | Begin streaming text |
| `synthesize-chunk` | Text chunk for streaming |
| `synthesize-stop` | End streaming, produce audio |

### Events Sent

| Event | Description |
|-------|-------------|
| `info` | Server capabilities and voices |
| `audio-start` | Begin audio stream |
| `audio-chunk` | PCM audio data |
| `audio-stop` | End audio stream |
| `synthesize-stopped` | Streaming complete |

## Development

```bash
pip install -e ".[dev]"
pytest
```
