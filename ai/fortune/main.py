"""Run from ai/ with uv run uvicorn fortune.main:app --no-proxy-headers --no-access-log."""

import secrets
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .config import Settings
from .errors import ERRORS, ErrorBody, ErrorDetail, ServiceError, documented_errors
from .explanations import Explanations
from .generator import generate
from .models import Chart, Reading
from .retrieval import Index
from .saju import interpret


def error_response(error: ServiceError) -> JSONResponse:
    status, message = ERRORS[error.code]
    headers = {"Cache-Control": "no-store"}
    if error.retry_after is not None:
        headers["Retry-After"] = str(error.retry_after)
    return JSONResponse(
        ErrorBody(error=ErrorDetail(code=error.code, message=message)).model_dump(),
        status_code=status,
        headers=headers,
    )


def create_app(
    settings: Settings | None = None,
    *,
    index: Index | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> FastAPI:
    settings = settings or Settings.load()
    index = index or Index.load()
    explanations = Explanations()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(24, connect=5),
            follow_redirects=False,
            trust_env=False,
            transport=transport,
        ) as client:
            app.state.client = client
            yield

    api = FastAPI(
        title="2027 신년운세 AI",
        version="1.0",
        lifespan=lifespan,
        swagger_ui_parameters={"supportedSubmitMethods": []},
    )

    @api.middleware("http")
    async def internal_only(request: Request, call_next):
        if request.url.path.startswith("/internal/"):
            if settings.internal_token:
                expected = f"Bearer {settings.internal_token}".encode()
                allowed = secrets.compare_digest(
                    request.headers.get("Authorization", "").encode(), expected
                )
            else:
                allowed = request.client and request.client.host in {"127.0.0.1", "::1"}
            if not allowed or "origin" in request.headers:
                return error_response(ServiceError("FORBIDDEN"))
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @api.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, exc: RequestValidationError):
        return error_response(ServiceError("INVALID_INPUT"))

    @api.exception_handler(ServiceError)
    async def service_error(request: Request, exc: ServiceError):
        return error_response(exc)

    @api.get("/health")
    async def health():
        ready = bool(index.size and (settings.mode == "local" or settings.api_key))
        return JSONResponse(
            {"ready": ready, "mode": settings.mode, "chunks": index.size},
            status_code=200 if ready else 503,
        )

    @api.post("/internal/v1/readings", responses=documented_errors(), summary="2027년 사주 풀이")
    async def readings(chart: Chart, request: Request) -> Reading:
        evidence = index.search(interpret(chart))
        return await generate(
            settings, request.app.state.client, chart, evidence, explanations.for_chart(chart)
        )

    return api


app = create_app()
