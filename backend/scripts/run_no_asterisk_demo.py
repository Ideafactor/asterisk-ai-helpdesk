from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = {
    "timeout": "payment.example.com 접속이 타임아웃됩니다",
    "docker": "결제 컨테이너 상태를 확인해 주세요",
    "restart": "결제 서버를 재시작해 주세요",
}


def main() -> int:
    scenario = sys.argv[1] if len(sys.argv) > 1 else "timeout"
    if scenario not in SCENARIOS:
        print(f"unknown scenario: {scenario}")
        print(f"available: {', '.join(sorted(SCENARIOS))}")
        return 2

    env = os.environ.copy()
    env["STT_FAKE_TEXT"] = SCENARIOS[scenario]
    env.setdefault("PYTHONPYCACHEPREFIX", "/private/tmp/ai_callcenter_pycache")

    server = subprocess.Popen(
        [sys.executable, "-m", "app.main"],
        cwd=ROOT,
        env=env,
        text=True,
    )
    try:
        time.sleep(1)
        client_args = [
            sys.executable,
            "scripts/simulate_audiosocket_call.py",
            scenario,
        ]
        if scenario == "restart":
            client_args.append("--approve")
        return subprocess.call(client_args, cwd=ROOT, env=env)
    finally:
        server.send_signal(signal.SIGINT)
        try:
            server.wait(timeout=3)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=3)


if __name__ == "__main__":
    raise SystemExit(main())
