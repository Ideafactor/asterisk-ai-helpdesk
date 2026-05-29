from __future__ import annotations

import os


class SpeechToText:
    """STT adapter.

    The default implementation is a deterministic placeholder so the backend
    can be tested without a model. Set `STT_FAKE_TEXT` during local demos, then
    replace this class with Whisper/Vosk integration for production.
    """

    def transcribe(self, pcm: bytes) -> str:
        return os.getenv("STT_FAKE_TEXT", "").strip()
