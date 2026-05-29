from __future__ import annotations

import re

from app.calls.session import ToolEvent
from app.config import settings
from app.tools import diagnostics


class ToolRegistry:
    def describe(self) -> str:
        return """\
Available read-only diagnostics:
- ping_host(host)
- curl_url(url)
- docker_ps()

State-changing actions require DTMF approval and default to dry-run.
"""

    def maybe_run_from_text(self, text: str) -> ToolEvent | None:
        lowered = text.lower()
        url = self._first_url(text)
        if url:
            output = diagnostics.curl_url(url)
            return ToolEvent("curl_url", {"url": url}, output, approved=True)
        host = self._first_host(text)
        if "ping" in lowered or "접속" in text or "타임아웃" in text:
            output = diagnostics.ping_host(host or "127.0.0.1")
            return ToolEvent("ping_host", {"host": host or "127.0.0.1"}, output, approved=True)
        if "docker" in lowered or "컨테이너" in text:
            output = diagnostics.docker_ps()
            return ToolEvent("docker_ps", {}, output, approved=True)
        if "재시작" in text or "restart" in lowered:
            return ToolEvent("action:restart_service", {}, "재시작은 승인 후 실행됩니다.", approved=False)
        return None

    def run_action(self, action_name: str, approved: bool) -> str:
        if not approved:
            return "승인이 확인되지 않아 실행하지 않았습니다."
        if settings.dry_run_actions:
            return "드라이런 모드라 실제 변경은 수행하지 않았습니다."
        if action_name == "action:restart_service":
            return "재시작 액션 훅은 아직 연결되지 않았습니다."
        return "알 수 없는 액션입니다."

    def _first_url(self, text: str) -> str | None:
        match = re.search(r"https?://[^\s,]+", text)
        return match.group(0) if match else None

    def _first_host(self, text: str) -> str | None:
        match = re.search(r"\b(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}\b|\b\d{1,3}(?:\.\d{1,3}){3}\b", text)
        return match.group(0) if match else None
