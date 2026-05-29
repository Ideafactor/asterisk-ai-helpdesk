from __future__ import annotations

import logging
import socketserver
from dataclasses import dataclass

from app.audiosocket.protocol import MessageType, read_message
from app.calls.coordinator import CallCoordinator

logger = logging.getLogger(__name__)


@dataclass
class AudioSocketServer:
    host: str
    port: int
    coordinator: CallCoordinator

    def serve_forever(self) -> None:
        handler = self._make_handler()

        class ThreadedServer(socketserver.ThreadingTCPServer):
            allow_reuse_address = True
            daemon_threads = True

        with ThreadedServer((self.host, self.port), handler) as server:
            logger.info("AudioSocket server listening on %s:%s", self.host, self.port)
            server.serve_forever()

    def _make_handler(self):
        coordinator = self.coordinator

        class AudioSocketHandler(socketserver.BaseRequestHandler):
            call_uuid: str | None = None

            def handle(self) -> None:
                logger.info("AudioSocket connection from %s", self.client_address)
                while True:
                    message = read_message(self.request)
                    if message.type == MessageType.UUID:
                        self.call_uuid = message.payload.decode("utf-8", errors="replace")
                        coordinator.start_call(self.call_uuid, self.request)
                    elif message.type == MessageType.AUDIO:
                        coordinator.receive_audio(self._require_uuid(), message.payload)
                    elif message.type == MessageType.DTMF:
                        digit = message.payload.decode("ascii", errors="ignore")
                        coordinator.receive_dtmf(self._require_uuid(), digit)
                    elif message.type == MessageType.HANGUP:
                        coordinator.end_call(self._require_uuid())
                        return
                    elif message.type == MessageType.ERROR:
                        logger.warning("AudioSocket error from %s: %r", self.call_uuid, message.payload)

            def finish(self) -> None:
                if self.call_uuid:
                    coordinator.end_call(self.call_uuid)

            def _require_uuid(self) -> str:
                if not self.call_uuid:
                    raise RuntimeError("received call event before UUID message")
                return self.call_uuid

        return AudioSocketHandler
