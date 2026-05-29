from __future__ import annotations

import audioop


class EnergyVAD:
    """Small fallback VAD for local testing.

    Production should swap this for Silero VAD. The interface is deliberately
    tiny so the call coordinator does not depend on a specific model runtime.
    """

    def __init__(
        self,
        silence_rms: int = 250,
        min_buffer_bytes: int = 320 * 20,
        max_buffer_bytes: int = 320 * 250,
        silence_frames_to_flush: int = 12,
    ) -> None:
        self.silence_rms = silence_rms
        self.min_buffer_bytes = min_buffer_bytes
        self.max_buffer_bytes = max_buffer_bytes
        self.silence_frames_to_flush = silence_frames_to_flush
        self._silent_frames = 0
        self._saw_voice = False

    def should_flush(self, frame: bytes, buffer: bytearray) -> bool:
        rms = audioop.rms(frame, 2)
        if rms < self.silence_rms:
            self._silent_frames += 1
        else:
            self._saw_voice = True
            self._silent_frames = 0

        if len(buffer) >= self.max_buffer_bytes:
            self._saw_voice = False
            self._silent_frames = 0
            return True
        should_flush = (
            self._saw_voice
            and len(buffer) >= self.min_buffer_bytes
            and self._silent_frames >= self.silence_frames_to_flush
        )
        if should_flush:
            self._saw_voice = False
            self._silent_frames = 0
        return should_flush
