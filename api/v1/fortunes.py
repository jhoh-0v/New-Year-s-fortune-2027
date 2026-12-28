"""Vercel entrypoint. Only the public FastAPI application is routed externally."""

from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from ai.fortune.main import app as ai
from backend.app.ai_client import create_client
from backend.app.main import create_app


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Keep the internal API contract without a second server or public AI route.
    transport = httpx.ASGITransport(app=ai, client=("127.0.0.1", 0))
    async with ai.router.lifespan_context(ai), create_client(transport=transport) as client:
        app.state.ai_client = client
        yield


app = create_app(lifespan=lifespan)
