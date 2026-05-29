from __future__ import annotations

import os
from dataclasses import dataclass


def _bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    audio_socket_host: str = os.getenv("AUDIO_SOCKET_HOST", "0.0.0.0")
    audio_socket_port: int = int(os.getenv("AUDIO_SOCKET_PORT", "9092"))
    hermes_api_base_url: str = os.getenv(
        "HERMES_API_BASE_URL", "http://127.0.0.1:8642"
    )
    hermes_model: str = os.getenv("HERMES_MODEL", "hermes")
    tool_timeout_seconds: float = float(os.getenv("TOOL_TIMEOUT_SECONDS", "5"))
    dry_run_actions: bool = _bool_env("IT_SUPPORT_DRY_RUN", True)


settings = Settings()
