# AI Callcenter MVP 1

MVP 1 implements a tool-driven autonomous IT support agent over Asterisk
AudioSocket. The first milestone is intentionally conservative: diagnose
issues over a phone call, summarize findings, and require approval before any
state-changing action.

## Local development

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python3 -m app.main
```

The AudioSocket server listens on `0.0.0.0:9092` by default.

## Configuration

Environment variables:

- `AUDIO_SOCKET_HOST`: bind host, default `0.0.0.0`
- `AUDIO_SOCKET_PORT`: bind port, default `9092`
- `HERMES_API_BASE_URL`: OpenAI-compatible Hermes endpoint, default
  `http://127.0.0.1:8642`
- `HERMES_MODEL`: model name to send to the API, default `hermes`
- `IT_SUPPORT_DRY_RUN`: keep actions read-only, default `true`

See `configs/asterisk/extensions_custom.conf.example` and
`configs/hermes/MEMORY.md.example` for deployment-side examples.

## Smoke test without Asterisk

You can run the server and client separately.

In one terminal:

```bash
cd backend
STT_FAKE_TEXT="payment.example.com 접속이 타임아웃됩니다" python3 -m app.main
```

In another terminal:

```bash
cd backend
python3 scripts/simulate_audiosocket_call.py
```

Or run a complete no-Asterisk demo in one command:

```bash
cd backend
python3 scripts/run_no_asterisk_demo.py timeout
python3 scripts/run_no_asterisk_demo.py docker
python3 scripts/run_no_asterisk_demo.py restart
```

Available scenarios:

- `timeout`: simulates a caller reporting a web timeout.
- `docker`: simulates a caller asking for container status.
- `restart`: simulates a caller asking for a restart and sends DTMF `1` to
  exercise the approval path.
