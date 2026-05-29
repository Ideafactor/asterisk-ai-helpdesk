from __future__ import annotations

import socket
from dataclasses import dataclass, field


@dataclass
class ToolEvent:
    name: str
    args: dict[str, str]
    output: str
    approved: bool = False


@dataclass
class CallSession:
    call_uuid: str
    socket: socket.socket
    audio_buffer: bytearray = field(default_factory=bytearray)
    transcript: list[str] = field(default_factory=list)
    tool_events: list[ToolEvent] = field(default_factory=list)
    pending_approval: str | None = None
    closed: bool = False
