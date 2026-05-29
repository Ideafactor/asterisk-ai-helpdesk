from __future__ import annotations

import socket

from app.audiosocket.frames import iter_audio_frames
from app.audiosocket.protocol import MessageType, encode_message, read_message


def test_encode_and_read_message_round_trip():
    left, right = socket.socketpair()
    try:
        left.sendall(encode_message(MessageType.UUID, b"call-123"))
        message = read_message(right)
        assert message.type == MessageType.UUID
        assert message.payload == b"call-123"
    finally:
        left.close()
        right.close()


def test_iter_audio_frames_pads_final_frame():
    frames = list(iter_audio_frames(b"abc", frame_size=4))
    assert frames == [b"abc\x00"]


def test_iter_audio_frames_splits_exact_frames():
    frames = list(iter_audio_frames(b"abcdefgh", frame_size=4))
    assert frames == [b"abcd", b"efgh"]
