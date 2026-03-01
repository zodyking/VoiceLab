# VoiceCore Add-on

A lightweight text-to-speech engine for Home Assistant using the Wyoming protocol.

## Installation

1. Add this repository to your Home Assistant Supervisor
2. Install the "VoiceCore" app
3. Configure your preferred voice
4. Start the add-on
5. The Wyoming integration will automatically discover it

## Configuration

### Options

| Option | Description | Default |
|--------|-------------|---------|
| `voice` | Voice model to use (e.g., `en_US-lessac-medium`) | `en_US-lessac-medium` |
| `speaker` | Speaker ID for multi-speaker models | `0` |
| `length_scale` | Speech speed (lower = faster) | `1.0` |
| `noise_scale` | Phoneme noise | `0.667` |
| `noise_w` | Phoneme width noise | `0.333` |
| `max_piper_procs` | Max concurrent Piper processes | `1` |
| `debug_logging` | Enable debug logs | `false` |
| `update_voices` | Auto-download voice updates | `true` |

### Available Voices

Voice models are automatically downloaded from the Piper voices repository. Common voices:

- `en_US-lessac-medium` - US English, medium quality
- `en_US-amy-medium` - US English, female
- `en_GB-alba-medium` - UK English, female
- `de_DE-thorsten-medium` - German
- `fr_FR-upmc-medium` - French

See [Piper voices](https://github.com/rhasspy/piper/blob/master/VOICES.md) for the full list.

## Ports

- **10200**: Wyoming protocol (TCP)
- **5000**: HTTP API

## Wyoming Integration

This add-on is discovered automatically by Home Assistant's Wyoming integration. After starting the add-on:

1. Go to Settings → Devices & Services
2. Look for "VoiceCore" in the discovered section
3. Click "Configure" to set up

## Custom Voices

To use custom-trained voices:

1. Export your voice as `voice.onnx` + `voice.onnx.json`
2. Place files in `/share/voicecore/voices/`
3. Set the `voice` option to the filename (without extension)

## Support

For issues and feature requests, visit the [GitHub repository](https://github.com/user/voicecore).
