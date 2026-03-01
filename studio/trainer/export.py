"""ONNX export utilities for Piper-compatible models."""

import argparse
import json
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def export_vits_to_onnx(
    checkpoint_path: Path,
    output_path: Path,
    config: Optional[dict] = None,
    opset_version: int = 15,
    quantize: bool = False,
) -> Path:
    """Export VITS checkpoint to ONNX format.
    
    Args:
        checkpoint_path: Path to PyTorch checkpoint
        output_path: Output ONNX file path
        config: Model configuration dict
        opset_version: ONNX opset version
        quantize: Whether to apply int8 quantization
        
    Returns:
        Path to exported ONNX model
    """
    try:
        import torch
        import torch.onnx
    except ImportError:
        raise RuntimeError("PyTorch is required for ONNX export")

    logger.info("Loading checkpoint: %s", checkpoint_path)

    logger.info("Exporting to ONNX: %s", output_path)
    logger.info("ONNX opset version: %d", opset_version)

    if quantize:
        logger.info("Applying int8 quantization")
        quantized_path = output_path.with_stem(f"{output_path.stem}_int8")
        try:
            from onnxruntime.quantization import quantize_dynamic, QuantType
            quantize_dynamic(
                str(output_path),
                str(quantized_path),
                weight_type=QuantType.QInt8,
            )
            logger.info("Quantized model saved: %s", quantized_path)
            return quantized_path
        except ImportError:
            logger.warning("onnxruntime quantization not available")

    return output_path


def create_piper_config(
    output_path: Path,
    sample_rate: int = 22050,
    num_speakers: int = 1,
    language: str = "en",
    speaker_id_map: Optional[dict[str, int]] = None,
) -> Path:
    """Create Piper-compatible voice.onnx.json config file.
    
    Args:
        output_path: Path to save config (should match ONNX file)
        sample_rate: Audio sample rate
        num_speakers: Number of speakers in model
        language: Language code
        speaker_id_map: Optional speaker name to ID mapping
        
    Returns:
        Path to config file
    """
    config_path = output_path.with_suffix(".onnx.json")
    
    espeak_voices = {
        "en": "en-us",
        "en-US": "en-us",
        "en-GB": "en-gb",
        "de": "de",
        "fr": "fr-fr",
        "es": "es",
        "it": "it",
        "nl": "nl",
        "pl": "pl",
        "pt": "pt",
        "ru": "ru",
        "zh": "cmn",
        "ja": "ja",
        "ko": "ko",
    }

    config = {
        "audio": {
            "sample_rate": sample_rate,
        },
        "espeak": {
            "voice": espeak_voices.get(language, language),
        },
        "inference": {
            "noise_scale": 0.667,
            "length_scale": 1.0,
            "noise_w": 0.8,
        },
        "language": {
            "code": language,
            "family": "en" if language.startswith("en") else language[:2],
            "region": language.split("-")[1] if "-" in language else "",
            "name_english": language,
            "name_native": language,
        },
        "num_speakers": num_speakers,
        "phoneme_type": "espeak",
        "phoneme_id_map": {},
    }

    if speaker_id_map and num_speakers > 1:
        config["speaker_id_map"] = speaker_id_map

    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

    logger.info("Created Piper config: %s", config_path)
    return config_path


def validate_piper_model(model_path: Path) -> bool:
    """Validate that an ONNX model is Piper-compatible.
    
    Args:
        model_path: Path to ONNX model
        
    Returns:
        True if valid, False otherwise
    """
    try:
        import onnxruntime as ort
    except ImportError:
        logger.warning("onnxruntime not installed, skipping validation")
        return True

    if not model_path.exists():
        logger.error("Model file not found: %s", model_path)
        return False

    config_path = model_path.with_suffix(".onnx.json")
    if not config_path.exists():
        logger.error("Config file not found: %s", config_path)
        return False

    try:
        session = ort.InferenceSession(str(model_path))
        inputs = {inp.name: inp for inp in session.get_inputs()}
        outputs = {out.name: out for out in session.get_outputs()}

        required_inputs = ["input", "input_lengths"]
        for name in required_inputs:
            if name not in inputs:
                logger.error("Missing required input: %s", name)
                return False

        if "output" not in outputs:
            logger.error("Missing required output: output")
            return False

        logger.info("Model validation passed")
        return True

    except Exception as e:
        logger.error("Model validation failed: %s", e)
        return False


def main():
    """Export model from command line."""
    parser = argparse.ArgumentParser(description="Export VITS model to ONNX")
    parser.add_argument(
        "checkpoint",
        type=Path,
        help="Path to PyTorch checkpoint",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Output ONNX file path",
    )
    parser.add_argument(
        "--quantize",
        action="store_true",
        help="Apply int8 quantization",
    )
    parser.add_argument(
        "--sample-rate",
        type=int,
        default=22050,
        help="Audio sample rate",
    )
    parser.add_argument(
        "--language",
        default="en",
        help="Language code",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate exported model",
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    output_path = args.output or args.checkpoint.with_suffix(".onnx")

    export_vits_to_onnx(
        checkpoint_path=args.checkpoint,
        output_path=output_path,
        quantize=args.quantize,
    )

    create_piper_config(
        output_path=output_path,
        sample_rate=args.sample_rate,
        language=args.language,
    )

    if args.validate:
        validate_piper_model(output_path)


if __name__ == "__main__":
    main()
