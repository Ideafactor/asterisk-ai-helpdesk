from __future__ import annotations

from app.tools.registry import ToolRegistry


def test_restart_requires_approval():
    event = ToolRegistry().maybe_run_from_text("결제 서버를 재시작해 주세요")
    assert event is not None
    assert event.name == "action:restart_service"
    assert event.approved is False


def test_url_uses_curl_tool(monkeypatch):
    monkeypatch.setattr("app.tools.diagnostics.curl_url", lambda url: f"checked {url}")
    event = ToolRegistry().maybe_run_from_text("https://example.com 이 안 됩니다")
    assert event is not None
    assert event.name == "curl_url"
    assert event.output == "checked https://example.com"
