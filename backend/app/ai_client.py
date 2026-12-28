"""내부 AI 서버 호출 (POST /internal/v1/readings)."""

import asyncio
import os

import httpx
from pydantic import ValidationError

from .schemas import Chart, Reading

AI_BASE_URL = os.getenv("AI_BASE_URL", "http://127.0.0.1:8000")
# AI 서버를 다른 컴퓨터에 둘 때 AI와 같은 값을 설정한다.
AI_INTERNAL_TOKEN = os.getenv("AI_INTERNAL_TOKEN", "").strip()
AI_TIMEOUT_SECONDS = 30.0

# code -> (HTTP 상태, 화면에 보여 줄 문구). AI 서버의 원문 메시지는 전달하지 않는다.
ERRORS = {
    "RATE_LIMITED": (429, "요청이 많습니다. 잠시 후 다시 시도해 주세요."),
    "INVALID_AI_RESPONSE": (502, "풀이를 만들지 못했어요. 다시 시도해 주세요."),
    "INSUFFICIENT_EVIDENCE": (503, "지금은 풀이를 제공하기 어려워요."),
    "AI_UNAVAILABLE": (503, "잠시 후 다시 시도해 주세요."),
    "AI_TIMEOUT": (504, "풀이 시간이 오래 걸리고 있어요. 다시 시도해 주세요."),
}


class AIError(Exception):
    def __init__(self, code: str, retry_after: str | None = None):
        super().__init__(code)
        self.code = code
        self.retry_after = retry_after
        self.status, self.message = ERRORS[code]


def create_client(*, transport: httpx.AsyncBaseTransport | None = None) -> httpx.AsyncClient:
    # 내부망 호출이므로 시스템 프록시 설정은 쓰지 않는다. 전체 시간 제한은 아래에서 건다.
    headers = {}
    if AI_INTERNAL_TOKEN:
        headers["Authorization"] = f"Bearer {AI_INTERNAL_TOKEN}"
    return httpx.AsyncClient(
        base_url=AI_BASE_URL, headers=headers, timeout=None, trust_env=False, transport=transport
    )


def _error_code(response: httpx.Response) -> str:
    try:
        code = response.json()["error"]["code"]
    except (ValueError, KeyError, TypeError):
        return "AI_UNAVAILABLE"
    return code if isinstance(code, str) and code in ERRORS else "AI_UNAVAILABLE"


async def request_reading(client: httpx.AsyncClient, chart: Chart) -> Reading:
    try:
        async with asyncio.timeout(AI_TIMEOUT_SECONDS):
            response = await client.post(
                "/internal/v1/readings", json=chart.model_dump()
            )
    except (TimeoutError, httpx.TimeoutException):
        raise AIError("AI_TIMEOUT") from None
    except httpx.HTTPError:
        raise AIError("AI_UNAVAILABLE") from None

    if response.status_code != 200:
        code = _error_code(response)
        if code == "RATE_LIMITED":
            delay = response.headers.get("Retry-After", "")
            raise AIError(code, delay if delay.isdecimal() else "30")
        raise AIError(code)
    try:
        return Reading.model_validate_json(response.content)
    except ValidationError:
        raise AIError("INVALID_AI_RESPONSE") from None
