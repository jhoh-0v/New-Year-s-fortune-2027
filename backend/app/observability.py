"""응답 헤더와 로그. 요청 ID, 처리 시간, 상태, 오류 코드만 남긴다.

생년월일시, 원국, 풀이, IP, 예외 메시지는 기록하지 않는다.
"""

import logging
import time
import uuid

from fastapi import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger("fortune")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


async def log_and_protect(request: Request, call_next):
    request_id = uuid.uuid4().hex[:12]
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception as exc:
        # 예외 메시지와 traceback에는 입력값이 섞일 수 있어 종류만 남긴다.
        logger.error("request_id=%s exception=%s", request_id, type(exc).__name__)
        request.state.error_code = "INTERNAL_ERROR"
        error = {
            "code": "INTERNAL_ERROR",
            "field": None,
            "message": "잠시 후 다시 시도해 주세요.",
        }
        response = JSONResponse(status_code=500, content={"error": error})

    response.headers["Cache-Control"] = "no-store"
    logger.info(
        "request_id=%s status=%d duration_ms=%d error=%s",
        request_id,
        response.status_code,
        (time.perf_counter() - started) * 1000,
        getattr(request.state, "error_code", "-"),
    )
    return response
