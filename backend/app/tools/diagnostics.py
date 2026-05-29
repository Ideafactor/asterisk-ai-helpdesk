from __future__ import annotations

import shlex
import subprocess

from app.config import settings


def _run(args: list[str]) -> str:
    completed = subprocess.run(
        args,
        check=False,
        capture_output=True,
        text=True,
        timeout=settings.tool_timeout_seconds,
    )
    output = (completed.stdout + completed.stderr).strip()
    return output[-2000:] if output else f"command exited with {completed.returncode}"


def ping_host(host: str) -> str:
    return _run(["ping", "-c", "2", "-W", "2", host])


def curl_url(url: str) -> str:
    return _run(["curl", "-I", "--max-time", "4", url])


def docker_ps() -> str:
    return _run(["docker", "ps", "--format", "{{.Names}}\t{{.Status}}"])


def sanitize_token(value: str) -> str:
    return shlex.quote(value.strip())
