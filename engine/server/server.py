"""Wyoming protocol TCP server."""

import asyncio
import logging
from pathlib import Path
from typing import Optional

from wyoming.event import Event, async_read_event, async_write_event

from .event_handler import TTSEventHandler

_LOGGER = logging.getLogger(__name__)


class TTSServer:
    """Wyoming protocol TTS server."""

    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 10200,
        piper_path: Optional[Path] = None,
        data_dir: Optional[Path] = None,
        default_voice: str = "en_US-lessac-medium",
        sample_rate: int = 22050,
        length_scale: float = 1.0,
        noise_scale: float = 0.667,
        noise_w: float = 0.333,
    ):
        self.host = host
        self.port = port
        self.handler = TTSEventHandler(
            piper_path=piper_path,
            data_dir=data_dir,
            default_voice=default_voice,
            sample_rate=sample_rate,
            length_scale=length_scale,
            noise_scale=noise_scale,
            noise_w=noise_w,
        )
        self._server: Optional[asyncio.Server] = None

    async def start(self) -> None:
        """Start the TCP server."""
        await self.handler.initialize()
        
        self._server = await asyncio.start_server(
            self._handle_client,
            self.host,
            self.port,
        )
        _LOGGER.info("TTS server listening on %s:%d", self.host, self.port)

    async def stop(self) -> None:
        """Stop the TCP server."""
        if self._server:
            self._server.close()
            await self._server.wait_closed()
            _LOGGER.info("TTS server stopped")

    async def serve_forever(self) -> None:
        """Run the server until cancelled."""
        if self._server:
            async with self._server:
                await self._server.serve_forever()

    async def _handle_client(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        """Handle a single client connection."""
        peer = writer.get_extra_info("peername")
        _LOGGER.debug("Client connected: %s", peer)

        try:
            while True:
                event = await async_read_event(reader)
                if event is None:
                    break

                _LOGGER.debug("Received event: %s", event.type)
                response_events = await self.handler.handle_event(event)

                if response_events:
                    for response in response_events:
                        await async_write_event(response, writer)
                    await writer.drain()

        except asyncio.CancelledError:
            _LOGGER.debug("Client connection cancelled: %s", peer)
        except Exception as e:
            _LOGGER.error("Error handling client %s: %s", peer, e)
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
            _LOGGER.debug("Client disconnected: %s", peer)
