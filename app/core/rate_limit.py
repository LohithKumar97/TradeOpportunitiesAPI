from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass(slots=True)
class RateLimitState:
    window_start: float
    count: int


class InMemoryRateLimiter:
    def __init__(self, *, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._states: dict[str, RateLimitState] = {}

    def check_and_increment(self, key: str) -> tuple[bool, int, int]:
        """
        Returns (allowed, remaining, reset_seconds).
        """
        now = time.time()
        st = self._states.get(key)
        if st is None or (now - st.window_start) >= self.window_seconds:
            st = RateLimitState(window_start=now, count=0)
            self._states[key] = st

        st.count += 1
        allowed = st.count <= self.max_requests
        remaining = max(0, self.max_requests - st.count)
        reset_seconds = max(0, int(st.window_start + self.window_seconds - now))
        return allowed, remaining, reset_seconds

