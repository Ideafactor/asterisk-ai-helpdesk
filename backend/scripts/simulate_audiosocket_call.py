from __future__ import annotations

import argparse
import os
import socket
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.audiosocket.frames import AUDIO_FRAME_BYTES
from app.audiosocket.protocol import MessageType, encode_message, read_message


SCENARIOS = {
    "timeout": "payment.example.com 접속이 타임아웃됩니다",
    "docker": "결제 컨테이너 상태를 확인해 주세요",
    "restart": "결제 서버를 재시작해 주세요",
}


def send_utterance(sock: socket.socket, voice_frames: int = 20, silence_frames: int = 20) -> None:
    # Send rough "voice" frames followed by silence to trigger the fallback
    # VAD flush path. Real calls send signed 16-bit linear PCM at 8kHz.
    voice = b"\xff\x03" * (AUDIO_FRAME_BYTES // 2)
    silence = b"\x00" * AUDIO_FRAME_BYTES
    for _ in range(voice_frames):
        sock.sendall(encode_message(MessageType.AUDIO, voice))
    for _ in range(silence_frames):
        sock.sendall(encode_message(MessageType.AUDIO, silence))


def read_audio_responses(sock: socket.socket, limit: int, timeout: float) -> int:
    sock.settimeout(timeout)
    received = 0
    try:
        while received < limit:
            message = read_message(sock)
            print(f"received {message.type.name}: {len(message.payload)} bytes")
            received += 1
    except (TimeoutError, socket.timeout):
        pass
    return received


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Simulate an Asterisk AudioSocket call without Asterisk."
    )
    parser.add_argument(
        "scenario",
        nargs="?",
        choices=sorted(SCENARIOS),
        default="timeout",
        help="demo scenario to print for STT_FAKE_TEXT setup",
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9092)
    parser.add_argument(
        "--approve",
        action="store_true",
        help="send DTMF 1 after the first response to approve pending actions",
    )
    parser.add_argument("--read-limit", type=int, default=12)
    args = parser.parse_args()

    scenario_text = SCENARIOS[args.scenario]
    configured_text = os.getenv("STT_FAKE_TEXT")
    if configured_text != scenario_text:
        print("Set the server STT_FAKE_TEXT to match this simulated caller:")
        print(f"  STT_FAKE_TEXT={scenario_text!r}")

    call_uuid = str(uuid.uuid4())
    with socket.create_connection((args.host, args.port), timeout=5) as sock:
        sock.sendall(encode_message(MessageType.UUID, call_uuid.encode("utf-8")))
        send_utterance(sock)
        read_audio_responses(sock, args.read_limit, timeout=2)

        if args.approve:
            print("sending DTMF 1 approval")
            sock.sendall(encode_message(MessageType.DTMF, b"1"))
            time.sleep(0.1)
            read_audio_responses(sock, args.read_limit, timeout=2)

        sock.sendall(encode_message(MessageType.HANGUP))


if __name__ == "__main__":
    main()
