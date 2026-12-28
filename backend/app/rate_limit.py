"""IP별 호출량 제한. 메모리에 저장하므로 서버 프로세스 하나를 기준으로 한다."""

import math
import os
import time
from collections import deque

WINDOW_SECONDS = 60
LIMIT = int(os.getenv("RATE_LIMIT_PER_MINUTE", "5"))


class RateLimited(Exception):
    def __init__(self, retry_after: int):
        super().__init__(retry_after)
        self.retry_after = retry_after


class RateLimiter:
    def __init__(self, limit: int = LIMIT, clock=time.monotonic):
        self.limit = limit
        self.clock = clock
        self.hits: dict[str, deque[float]] = {}
        self.next_cleanup = 0.0

    def check(self, key: str) -> None:
        """허용하면 기록하고, 한도를 넘으면 RateLimited를 던진다."""
        now = self.clock()
        self._cleanup(now)
        hits = self.hits.setdefault(key, deque())
        while hits and hits[0] <= now - WINDOW_SECONDS:
            hits.popleft()
        if len(hits) >= self.limit:
            raise RateLimited(max(1, math.ceil(hits[0] + WINDOW_SECONDS - now)))
        hits.append(now)

    def _cleanup(self, now: float) -> None:
        # 다시 오지 않는 IP의 기록이 쌓이지 않게 1분마다 지운다.
        if now < self.next_cleanup:
            return
        self.next_cleanup = now + WINDOW_SECONDS
        for key in [k for k, v in self.hits.items() if v[-1] <= now - WINDOW_SECONDS]:
            del self.hits[key]

    def reset(self) -> None:
        self.hits.clear()


limiter = RateLimiter()
