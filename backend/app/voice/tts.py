from __future__ import annotations


class TextToSpeech:
    """TTS adapter returning short silence by default.

    Production should replace this with a streaming TTS provider that emits
    signed 16-bit linear PCM at 8kHz.
    """

    def synthesize(self, text: str) -> bytes:
        del text
        return b"\x00\x00" * 800
