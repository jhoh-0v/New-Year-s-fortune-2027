import httpx
import pytest
from fastapi.testclient import TestClient

from app import main
from app.observability import logger
from app.rate_limit import RateLimited, RateLimiter
from fake_ai import app as fake_ai_app

URL = "/api/v1/fortunes"
BIRTH = {"birthDate": "2000-01-07", "birthTime": "12:30"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setitem(
        main.app.dependency_overrides,
        main.get_ai_client,
        lambda: httpx.AsyncClient(
            transport=httpx.ASGITransport(app=fake_ai_app), base_url="http://ai"
        ),
    )
    return TestClient(main.app)


@pytest.fixture
def logs(monkeypatch):
    lines = []
    for level in ("info", "error"):
        monkeypatch.setattr(logger, level, lambda msg, *args: lines.append(msg % args))
    return lines


def test_limit_window_and_keys():
    now = [0.0]
    limiter = RateLimiter(limit=2, clock=lambda: now[0])
    limiter.check("a")
    limiter.check("a")
    now[0] = 20.5
    with pytest.raises(RateLimited) as exc:
        limiter.check("a")
    assert exc.value.retry_after == 40
    limiter.check("b")
    now[0] = 60.0
    limiter.check("a")
    now[0] = 200.0
    limiter.check("c")
    assert set(limiter.hits) == {"c"}


def test_sixth_request_is_rejected_without_calling_ai(client):
    for _ in range(10):  # 입력 오류는 세지 않는다.
        assert client.post(URL, json={}).status_code == 400
    for _ in range(5):
        assert client.post(URL, json=BIRTH).status_code == 200
    res = client.post(URL, json=BIRTH)
    assert res.status_code == 429
    assert res.json()["error"]["code"] == "RATE_LIMITED"
    assert 1 <= int(res.headers["Retry-After"]) <= 60
    assert res.headers["Cache-Control"] == "no-store"


def test_no_store_on_every_response(client):
    for res in (
        client.post(URL, json=BIRTH),
        client.post(URL, json={}),
        client.get("/none"),
    ):
        assert res.headers["Cache-Control"] == "no-store"


def test_logs_have_no_personal_data(client, logs):
    client.post(URL, json=BIRTH)
    client.post(URL, json={"birthDate": "1999-13-45", "birthTime": "12:30"})
    text = "\n".join(logs)
    assert "status=200" in text and "error=INVALID_INPUT" in text
    for secret in ("2000-01-07", "1999-13-45", "12:30", "기묘", "갑자", "testclient"):
        assert secret not in text


def test_unexpected_error_hides_details(client, logs, monkeypatch):
    def broken(birth):
        raise ValueError(f"bad {birth}")

    monkeypatch.setattr(main, "calculate_chart", broken)
    res = client.post(URL, json=BIRTH)
    assert res.status_code == 500
    assert res.json()["error"]["code"] == "INTERNAL_ERROR"
    assert res.headers["Cache-Control"] == "no-store"
    assert "exception=ValueError" in logs[0]
    assert "2000" not in "\n".join(logs) + res.text
