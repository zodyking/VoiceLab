"""Main entry point for TTS Engine server."""

import argparse
import asyncio
import logging
import sys
from pathlib import Path

from .server import TTSServer

_LOGGER = logging.getLogger(__name__)


def main() -> None:
    """Run the TTS engine server."""
    parser = argparse.ArgumentParser(description="TTS Engine - Wyoming TTS Server")
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Host to bind to (default: 0.0.0.0)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=10200,
        help="Port to listen on (default: 10200)",
    )
    parser.add_argument(
        "--piper",
        type=Path,
        default=None,
        help="Path to Piper binary",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path("./data"),
        help="Directory for voice models (default: ./data)",
    )
    parser.add_argument(
        "--voice",
        default="en_US-lessac-medium",
        help="Default voice name (default: en_US-lessac-medium)",
    )
    parser.add_argument(
        "--sample-rate",
        type=int,
        default=22050,
        help="Audio sample rate (default: 22050)",
    )
    parser.add_argument(
        "--length-scale",
        type=float,
        default=1.0,
        help="Speech length scale (default: 1.0)",
    )
    parser.add_argument(
        "--noise-scale",
        type=float,
        default=0.667,
        help="Noise scale (default: 0.667)",
    )
    parser.add_argument(
        "--noise-w",
        type=float,
        default=0.333,
        help="Noise width (default: 0.333)",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging",
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    server = TTSServer(
        host=args.host,
        port=args.port,
        piper_path=args.piper,
        data_dir=args.data_dir,
        default_voice=args.voice,
        sample_rate=args.sample_rate,
        length_scale=args.length_scale,
        noise_scale=args.noise_scale,
        noise_w=args.noise_w,
    )

    _LOGGER.info("Starting TTS Engine server...")
    _LOGGER.info("Data directory: %s", args.data_dir)
    if args.piper:
        _LOGGER.info("Piper binary: %s", args.piper)
    else:
        _LOGGER.warning("No Piper binary specified, using dummy audio")

    try:
        asyncio.run(_run_server(server))
    except KeyboardInterrupt:
        _LOGGER.info("Shutting down...")
        sys.exit(0)


async def _run_server(server: TTSServer) -> None:
    """Run the server with graceful shutdown."""
    await server.start()
    try:
        await server.serve_forever()
    except asyncio.CancelledError:
        pass
    finally:
        await server.stop()


if __name__ == "__main__":
    main()
