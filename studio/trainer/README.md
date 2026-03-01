# VoiceLab Trainer

Training pipeline for creating custom Piper-compatible voice models.

## Overview

This module provides tools for:
- Dataset preparation
- VITS model training
- ONNX export for use with Piper/VoiceCore

## Requirements

### System Dependencies
- Python 3.10+
- espeak-ng (for phonemization)
- CUDA toolkit (optional, for GPU training)

### Python Dependencies

```bash
pip install -r requirements.txt

# For GPU training (install PyTorch with CUDA)
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu118
```

## Usage

### 1. Prepare Dataset

Create a dataset in VoiceLab with:
- Audio recordings (WAV, 22050 Hz recommended)
- Transcriptions for each recording

### 2. Train Model

```bash
python train.py \
    --dataset /path/to/dataset \
    --output ./output \
    --name my_voice \
    --epochs 100 \
    --export
```

### 3. Export to ONNX

If not using `--export` during training:

```bash
python export.py checkpoint.pt \
    --output my_voice.onnx \
    --language en \
    --validate
```

### 4. Use in VoiceCore

Copy the exported files to the VoiceCore data directory:
- `my_voice.onnx`
- `my_voice.onnx.json`

## Configuration

Training parameters can be adjusted in `config.py`:

| Parameter | Default | Description |
|-----------|---------|-------------|
| epochs | 100 | Training epochs |
| batch_size | 8 | Batch size |
| learning_rate | 2e-4 | Learning rate |
| sample_rate | 22050 | Audio sample rate |

## Model Architecture

This trainer uses the VITS architecture:
- Variational Inference Text-to-Speech
- End-to-end training
- High-quality voice synthesis

## Output Format

Models are exported in Piper-compatible format:
- `voice.onnx` - ONNX model file
- `voice.onnx.json` - Configuration (sample rate, language, phoneme map)

## Notes

- Training requires a GPU for reasonable speed
- Minimum ~100 samples recommended for basic quality
- ~500+ samples recommended for high quality
- Training time: ~1-2 hours per 100 epochs on modern GPU
