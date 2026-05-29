from __future__ import annotations

AUDIO_FRAME_BYTES = 320


def iter_audio_frames(pcm: bytes, frame_size: int = AUDIO_FRAME_BYTES):
    """Yield exact-size AudioSocket audio frames, padding the final frame."""
    if frame_size <= 0:
        raise ValueError("frame_size must be positive")
    for offset in range(0, len(pcm), frame_size):
        chunk = pcm[offset : offset + frame_size]
        if len(chunk) < frame_size:
            chunk += b"\x00" * (frame_size - len(chunk))
        yield chunk
