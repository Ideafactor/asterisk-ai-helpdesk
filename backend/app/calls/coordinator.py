from __future__ import annotations

import logging
import socket
import threading

from app.audiosocket.frames import iter_audio_frames
from app.audiosocket.protocol import write_audio
from app.agent.hermes_client import HermesClient
from app.calls.session import CallSession
from app.tools.registry import ToolRegistry
from app.voice.stt import SpeechToText
from app.voice.tts import TextToSpeech
from app.voice.vad import EnergyVAD

logger = logging.getLogger(__name__)


class CallCoordinator:
    def __init__(
        self,
        stt: SpeechToText | None = None,
        tts: TextToSpeech | None = None,
        agent: HermesClient | None = None,
        tools: ToolRegistry | None = None,
        vad: EnergyVAD | None = None,
    ) -> None:
        self.sessions: dict[str, CallSession] = {}
        self.lock = threading.RLock()
        self.stt = stt or SpeechToText()
        self.tts = tts or TextToSpeech()
        self.agent = agent or HermesClient()
        self.tools = tools or ToolRegistry()
        self.vad = vad or EnergyVAD()

    def start_call(self, call_uuid: str, sock: socket.socket) -> None:
        with self.lock:
            self.sessions[call_uuid] = CallSession(call_uuid=call_uuid, socket=sock)
        logger.info("Call started: %s", call_uuid)
        self._speak(call_uuid, "안녕하세요. IT 헬프데스크입니다. 어떤 문제가 있으신가요?")

    def receive_audio(self, call_uuid: str, payload: bytes) -> None:
        session = self._session(call_uuid)
        if session.closed:
            return
        session.audio_buffer.extend(payload)
        if self.vad.should_flush(payload, session.audio_buffer):
            pcm = bytes(session.audio_buffer)
            session.audio_buffer.clear()
            self._handle_utterance(session, pcm)

    def receive_dtmf(self, call_uuid: str, digit: str) -> None:
        session = self._session(call_uuid)
        if digit == "1" and session.pending_approval:
            response = self.tools.run_action(session.pending_approval, approved=True)
            session.pending_approval = None
            self._speak(call_uuid, response)
        elif digit:
            self._speak(call_uuid, "승인하려면 1번을 눌러주세요.")

    def end_call(self, call_uuid: str) -> None:
        with self.lock:
            session = self.sessions.pop(call_uuid, None)
        if session and not session.closed:
            session.closed = True
            logger.info("Call ended: %s", call_uuid)

    def _handle_utterance(self, session: CallSession, pcm: bytes) -> None:
        text = self.stt.transcribe(pcm)
        if not text:
            return
        session.transcript.append(text)
        logger.info("Transcription for %s: %s", session.call_uuid, text)

        tool_context = self.tools.describe()
        answer = self.agent.chat(
            user_text=text,
            call_uuid=session.call_uuid,
            tool_context=tool_context,
        )
        tool_result = self.tools.maybe_run_from_text(text)
        if tool_result:
            session.tool_events.append(tool_result)
            answer = f"{answer}\n\n진단 결과: {tool_result.output}"
            if not tool_result.approved and tool_result.name.startswith("action:"):
                session.pending_approval = tool_result.name
                answer += "\n실행 승인이 필요합니다. 승인하시려면 1번을 눌러주세요."
        self._speak(session.call_uuid, answer)

    def _speak(self, call_uuid: str, text: str) -> None:
        session = self._session(call_uuid)
        if session.closed:
            return
        pcm = self.tts.synthesize(text)
        try:
            for frame in iter_audio_frames(pcm):
                write_audio(session.socket, frame)
        except OSError as exc:
            logger.info("Call socket closed while speaking for %s: %s", call_uuid, exc)
            session.closed = True

    def _session(self, call_uuid: str) -> CallSession:
        with self.lock:
            session = self.sessions.get(call_uuid)
        if not session:
            raise KeyError(f"unknown call UUID: {call_uuid}")
        return session
