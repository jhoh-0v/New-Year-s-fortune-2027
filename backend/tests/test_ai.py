import asyncio

import httpx
import pytest
from fastapi.testclient import TestClient

from app import ai_client
from app.main import app, get_ai_client

URL = "/api/v1/fortunes"
BIRTH = {"birthDate": "2000-01-07", "birthTime": "12:30"}
READING = dict.fromkeys(
    ["overview", "career", "wealth", "relationships", "action"], "문장"
)


@pytest.fixture
def call(monkeypatch):
    def run(handler):
        fake = httpx.AsyncClient(
            transport=httpx.MockTransport(handler), base_url="http://ai"
        )
        monkeypatch.setitem(app.dependency_overrides, get_ai_client, lambda: fake)
        return TestClient(app).post(URL, json=BIRTH)

    return run


def test_sends_only_chart(call):
    sent = []

    def handler(request):
        sent.append(request)
        return httpx.Response(200, json=READING)

    res = call(handler)
    assert res.status_code == 200
    assert res.json()["reading"] == READING
    assert sent[0].url.path == "/internal/v1/readings"
    assert set(httpx.Response(200, content=sent[0].content).json()) == {
        "targetYear", "targetGanji", "pillars"
    }


@pytest.mark.parametrize(
    "response, status, code",
    [
        (httpx.Response(200, content=b"not json"), 502, "INVALID_AI_RESPONSE"),
        (httpx.Response(200, json={"overview": "문장"}), 502, "INVALID_AI_RESPONSE"),
        (httpx.Response(200, json={**READING, "action": "  "}), 502, "INVALID_AI_RESPONSE"),
        (httpx.Response(200, json={**READING, "action": 1}), 502, "INVALID_AI_RESPONSE"),
        (httpx.Response(502, json={"error": {"code": "INVALID_AI_RESPONSE"}}), 502, "INVALID_AI_RESPONSE"),
        (httpx.Response(503, json={"error": {"code": "INSUFFICIENT_EVIDENCE"}}), 503, "INSUFFICIENT_EVIDENCE"),
        (httpx.Response(504, json={"error": {"code": "AI_TIMEOUT"}}), 504, "AI_TIMEOUT"),
        (httpx.Response(500, text="provider secret"), 503, "AI_UNAVAILABLE"),
        (httpx.Response(500, json={"error": {"code": ["x"]}}), 503, "AI_UNAVAILABLE"),
    ],
)
def test_ai_errors(call, response, status, code):
    res = call(lambda request: response)
    assert res.status_code == status
    error = res.json()["error"]
    assert (error["code"], error["field"]) == (code, None)
    assert "secret" not in res.text


def test_connection_failure(call):
    def handler(request):
        raise httpx.ConnectError("refused", request=request)

    res = call(handler)
    assert (res.status_code, res.json()["error"]["code"]) == (503, "AI_UNAVAILABLE")


def test_total_timeout(call, monkeypatch):
    monkeypatch.setattr(ai_client, "AI_TIMEOUT_SECONDS", 0.05)

    async def handler(request):
        await asyncio.sleep(1)
        return httpx.Response(200, json=READING)

    res = call(handler)
    assert (res.status_code, res.json()["error"]["code"]) == (504, "AI_TIMEOUT")


@pytest.mark.parametrize("header, expected", [("7", "7"), (None, "30")])
def test_rate_limit_is_forwarded(call, header, expected):
    headers = {"Retry-After": header} if header else {}
    body = {"error": {"code": "RATE_LIMITED"}}
    res = call(lambda request: httpx.Response(429, json=body, headers=headers))
    assert (res.status_code, res.json()["error"]["code"]) == (429, "RATE_LIMITED")
    assert res.headers["Retry-After"] == expected
