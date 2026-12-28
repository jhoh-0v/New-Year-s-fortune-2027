"""공개 API."""

import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .ai_client import AIError, create_client, request_reading
from .chart import calculate_chart
from .observability import log_and_protect
from .rate_limit import RateLimited, limiter
from .schemas import FortuneResponse
from .validation import InvalidInput, now_kst, parse_birth

router = APIRouter()


@asynccontextmanager
async def server_lifespan(app: FastAPI):
    async with create_client() as client:
        app.state.ai_client = client
        yield


def get_ai_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.ai_client


def client_ip(request: Request) -> str:
    if os.getenv("VERCEL") == "1":
        # Vercel이 설정하는 헤더다. 일반 서버는 Uvicorn이 확인한 연결 주소만 쓴다.
        ip = request.headers.get("x-vercel-forwarded-for")
        if ip:
            return ip.split(",", 1)[0].strip()
    return request.client.host if request.client else "unknown"


def handle_invalid_input(request: Request, exc: InvalidInput) -> JSONResponse:
    request.state.error_code = "INVALID_INPUT"
    error = {"code": "INVALID_INPUT", "field": exc.field, "message": exc.message}
    return JSONResponse(status_code=400, content={"error": error})


def handle_ai_error(request: Request, exc: AIError) -> JSONResponse:
    request.state.error_code = exc.code
    error = {"code": exc.code, "field": None, "message": exc.message}
    headers = {"Retry-After": exc.retry_after} if exc.retry_after else None
    return JSONResponse(
        status_code=exc.status, content={"error": error}, headers=headers
    )


def handle_rate_limited(request: Request, exc: RateLimited) -> JSONResponse:
    return handle_ai_error(request, AIError("RATE_LIMITED", str(exc.retry_after)))


@router.post("/api/v1/fortunes", response_model=FortuneResponse)
async def create_fortune(
    request: Request, ai_client: httpx.AsyncClient = Depends(get_ai_client)
) -> FortuneResponse:
    try:
        body = json.loads(await request.body())
    except (ValueError, RecursionError):
        body = None
    birth = parse_birth(body, now_kst())
    # 모델을 부르는 요청만 센다. 입력 오류는 한도에 포함하지 않는다.
    limiter.check(client_ip(request))
    chart = calculate_chart(birth)
    reading = await request_reading(ai_client, chart)
    return FortuneResponse(chart=chart, reading=reading)


def create_app(*, frontend_dir: Path | None = None, lifespan=server_lifespan) -> FastAPI:
    api = FastAPI(
        title="2027 신년운세 백엔드",
        lifespan=lifespan,
        exception_handlers={
            InvalidInput: handle_invalid_input,
            AIError: handle_ai_error,
            RateLimited: handle_rate_limited,
        },
    )
    api.middleware("http")(log_and_protect)
    api.include_router(router)
    # 정적 파일은 API 라우트 뒤에 등록한다. 개발 서버는 빌드 없이도 실행한다.
    if frontend_dir is not None:
        if not (frontend_dir / "index.html").is_file():
            raise RuntimeError("저장소 루트에서 npm --prefix frontend run build 를 먼저 실행하세요.")
        api.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
    return api


DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
app = create_app(frontend_dir=DIST if os.getenv("SERVE_FRONTEND") == "1" else None)
