"""공개 API."""

import json
from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from .ai_client import AIError, create_client, request_reading
from .chart import calculate_chart
from .schemas import FortuneResponse
from .validation import InvalidInput, now_kst, parse_birth

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with create_client() as client:
        app.state.ai_client = client
        yield


app = FastAPI(title="2027 신년운세 백엔드", lifespan=lifespan)


def get_ai_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.ai_client

@app.exception_handler(InvalidInput)
def handle_invalid_input(request: Request, exc: InvalidInput) -> JSONResponse:
    error = {"code": "INVALID_INPUT", "field": exc.field, "message": exc.message}
    return JSONResponse(status_code=400, content={"error": error})


@app.exception_handler(AIError)
def handle_ai_error(request: Request, exc: AIError) -> JSONResponse:
    error = {"code": exc.code, "field": None, "message": exc.message}
    headers = {"Retry-After": exc.retry_after} if exc.retry_after else None
    return JSONResponse(
        status_code=exc.status, content={"error": error}, headers=headers
    )


@app.post("/api/v1/fortunes", response_model=FortuneResponse)
async def create_fortune(
    request: Request, ai_client: httpx.AsyncClient = Depends(get_ai_client)
) -> FortuneResponse:
    try:
        body = json.loads(await request.body())
    except (ValueError, RecursionError):
        body = None
    birth = parse_birth(body, now_kst())
    chart = calculate_chart(birth)
    reading = await request_reading(ai_client, chart)
    return FortuneResponse(chart=chart, reading=reading)
