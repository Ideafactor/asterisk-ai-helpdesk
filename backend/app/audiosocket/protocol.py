from __future__ import annotations

import enum
import socket
import struct
from dataclasses import dataclass


class MessageType(enum.IntEnum):
    HANGUP = 0x00
    UUID = 0x01
    DTMF = 0x03
    AUDIO = 0x10
    ERROR = 0xFF


@dataclass(frozen=True)
class AudioSocketMessage:
    type: MessageType
    payload: bytes


def encode_message(message_type: MessageType, payload: bytes = b"") -> bytes:
    if len(payload) > 65535:
        raise ValueError("AudioSocket payload cannot exceed 65535 bytes")
    return bytes([message_type]) + struct.pack(">H", len(payload)) + payload


def recv_exact(sock: socket.socket, length: int) -> bytes:
    chunks: list[bytes] = []
    remaining = length
    while remaining:
        chunk = sock.recv(remaining)
        if not chunk:
            raise ConnectionError("socket closed while reading AudioSocket frame")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def read_message(sock: socket.socket) -> AudioSocketMessage:
    header = recv_exact(sock, 3)
    raw_type = header[0]
    payload_len = struct.unpack(">H", header[1:])[0]
    payload = recv_exact(sock, payload_len) if payload_len else b""
    try:
        message_type = MessageType(raw_type)
    except ValueError as exc:
        raise ValueError(f"unsupported AudioSocket message type: 0x{raw_type:02x}") from exc
    return AudioSocketMessage(type=message_type, payload=payload)


def write_audio(sock: socket.socket, pcm_frame: bytes) -> None:
    from app.audiosocket.frames import AUDIO_FRAME_BYTES

    if len(pcm_frame) != AUDIO_FRAME_BYTES:
        raise ValueError("AUDIO payload must be exactly 320 bytes")
    sock.sendall(encode_message(MessageType.AUDIO, pcm_frame))
