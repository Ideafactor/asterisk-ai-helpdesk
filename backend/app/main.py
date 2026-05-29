from __future__ import annotations

import logging

from app.audiosocket.server import AudioSocketServer
from app.calls.coordinator import CallCoordinator
from app.config import settings


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    coordinator = CallCoordinator()
    server = AudioSocketServer(
        host=settings.audio_socket_host,
        port=settings.audio_socket_port,
        coordinator=coordinator,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logging.getLogger(__name__).info("AudioSocket server stopped")


if __name__ == "__main__":
    main()
