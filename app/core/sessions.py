from __future__ import annotations

import secrets
import time
from dataclasses import dataclass

from itsdangerous import BadSignature, URLSafeSerializer

from app.settings import settings


@dataclass(slots=True)
class Session:
    session_id: str
    created_at: float
    last_seen_at: float


class SessionStore:
    """
    In-memory session store (no DB). Uses a signed cookie value as the session identifier.
    """

    def __init__(self) -> None:
        self._serializer = URLSafeSerializer(settings.jwt_secret, salt="session-id")
        self._sessions: dict[str, Session] = {}

    def new_session_id(self) -> str:
        return secrets.token_urlsafe(24)

    def sign(self, session_id: str) -> str:
        return self._serializer.dumps({"sid": session_id})

    def unsign(self, signed: str) -> str | None:
        try:
            payload = self._serializer.loads(signed)
        except BadSignature:
            return None
        sid = payload.get("sid") if isinstance(payload, dict) else None
        return sid if isinstance(sid, str) and sid else None

    def touch(self, session_id: str) -> Session:
        now = time.time()
        s = self._sessions.get(session_id)
        if s is None:
            s = Session(session_id=session_id, created_at=now, last_seen_at=now)
            self._sessions[session_id] = s
        else:
            s.last_seen_at = now
        return s


session_store = SessionStore()

