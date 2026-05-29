from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request

from app.agent.prompts import SYSTEM_PROMPT
from app.config import settings

logger = logging.getLogger(__name__)


class HermesClient:
    def __init__(
        self,
        base_url: str = settings.hermes_api_base_url,
        model: str = settings.hermes_model,
        timeout: float = 15,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def chat(self, user_text: str, call_uuid: str, tool_context: str) -> str:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "system", "content": f"Call UUID: {call_uuid}\n{tool_context}"},
                {"role": "user", "content": user_text},
            ],
            "stream": False,
        }
        request = urllib.request.Request(
            f"{self.base_url}/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            logger.warning("Hermes API unavailable: %s", exc)
            return "증상을 확인했습니다. 지금 기본 진단을 실행해 보겠습니다."

        return (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "진단 내용을 정리하고 있습니다.")
        )
