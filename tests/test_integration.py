"""Test the public API, calendar and RAG service together without a model key."""

import httpx
import pytest

from ai.fortune.config import Settings
from ai.fortune.main import create_app as create_ai
from api.v1 import fortunes
from backend.app import main
from backend.app.rate_limit import RateLimiter

ENDPOINT = "/api/v1/fortunes"
BIRTH = {"birthDate": "2000-01-07", "birthTime": "12:30"}


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def website(tmp_path, monkeypatch):
    # The API and static files must work together even on a machine without Node.
    (tmp_path / "index.html").write_text("<main>2027</main>", encoding="utf-8")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("export {};", encoding="utf-8")
    site = main.create_app(frontend_dir=tmp_path)
    monkeypatch.setattr(main, "limiter", RateLimiter(limit=5))
    ai = create_ai(Settings(mode="local"))
    transport = httpx.ASGITransport(app=ai, client=("127.0.0.1", 1234))
    async with (
        ai.router.lifespan_context(ai),
        httpx.AsyncClient(transport=transport, base_url="http://ai") as client,
    ):
        site.dependency_overrides[main.get_ai_client] = lambda: client
        yield site


def browser(site, ip):
    transport = httpx.ASGITransport(app=site, client=(ip, 1234))
    return httpx.AsyncClient(transport=transport, base_url="http://site")


@pytest.mark.anyio
async def test_website_and_reading_share_an_origin(website):
    async with browser(website, "192.0.2.1") as client:
        assert (await client.get("/")).text == "<main>2027</main>"
        assert (await client.get("/assets/app.js")).status_code == 200
        assert (await client.get("/api/missing")).status_code == 404
        response = await client.post(ENDPOINT, json=BIRTH)

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    result = response.json()
    assert result["chart"] == {
        "targetYear": 2027,
        "targetGanji": "정미",
        "pillars": {"year": "기묘", "month": "정축", "day": "갑자", "hour": "경오"},
    }
    reading = result["reading"]
    assert "갑자일주" in reading["overview"]
    for topic in ("overview", "career", "wealth", "relationships"):
        assert len(reading[topic].split("\n\n")) == 2
        assert 120 <= len(reading[topic]) <= 550
    assert 12 <= len(reading["action"]) <= 140


@pytest.mark.anyio
async def test_limit_is_per_client(website):
    async with browser(website, "192.0.2.1") as first, browser(website, "192.0.2.2") as second:
        for _ in range(5):
            assert (await first.post(ENDPOINT, json=BIRTH)).status_code == 200
        limited = await first.post(ENDPOINT, json=BIRTH)
        assert limited.status_code == 429
        assert int(limited.headers["retry-after"]) > 0
        assert (await second.post(ENDPOINT, json=BIRTH)).status_code == 200


def test_missing_build_has_a_clear_startup_error(tmp_path):
    with pytest.raises(RuntimeError, match="npm .*build"):
        main.create_app(frontend_dir=tmp_path)


@pytest.mark.anyio
async def test_vercel_function_keeps_ai_private_and_counts_forwarded_ips(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setattr(main, "limiter", RateLimiter(limit=1))
    monkeypatch.setattr(fortunes, "ai", create_ai(Settings(mode="local")))
    async with (
        fortunes.app.router.lifespan_context(fortunes.app),
        browser(fortunes.app, "127.0.0.1") as client,
    ):
        first = {"x-vercel-forwarded-for": "192.0.2.1"}
        second = {"x-vercel-forwarded-for": "192.0.2.2"}
        result = await client.post(ENDPOINT, headers=first, json=BIRTH)
        assert result.status_code == 200
        assert "갑자일주" in result.json()["reading"]["overview"]
        assert (await client.post(ENDPOINT, headers=first, json=BIRTH)).status_code == 429
        assert (await client.post(ENDPOINT, headers=second, json=BIRTH)).status_code == 200
        assert (await client.post("/internal/v1/readings", json={})).status_code == 404
