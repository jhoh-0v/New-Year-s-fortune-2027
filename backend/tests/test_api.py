from datetime import datetime

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app, get_ai_client
from app.validation import InvalidInput, parse_birth
from fake_ai import app as fake_ai_app

app.dependency_overrides[get_ai_client] = lambda: httpx.AsyncClient(
    transport=httpx.ASGITransport(app=fake_ai_app), base_url="http://ai"
)
client = TestClient(app)
URL = "/api/v1/fortunes"


def test_success():
    res = client.post(URL, json={"birthDate": "2000-01-07", "birthTime": "12:30"})
    assert res.status_code == 200
    body = res.json()
    assert body["chart"] == {
        "targetYear": 2027,
        "targetGanji": "정미",
        "pillars": {"year": "기묘", "month": "정축", "day": "갑자", "hour": "경오"},
    }
    assert set(body["reading"]) == {
        "overview", "career", "wealth", "relationships", "action"
    }


def test_leap_day_and_min_date_allowed():
    for birth_date in ("2000-02-29", "1901-01-01"):
        res = client.post(URL, json={"birthDate": birth_date, "birthTime": "00:00"})
        assert res.status_code == 200


@pytest.mark.parametrize(
    "payload, field",
    [
        ({"birthDate": "2001-02-29", "birthTime": "12:00"}, "birthDate"),
        ({"birthDate": "1900-12-31", "birthTime": "12:00"}, "birthDate"),
        ({"birthDate": "2000-1-7", "birthTime": "12:00"}, "birthDate"),
        ({"birthDate": "9999-01-01", "birthTime": "12:00"}, "birthDate"),
        ({"birthTime": "12:00"}, "birthDate"),
        ({"birthDate": "2000-01-07", "birthTime": "24:00"}, "birthTime"),
        ({"birthDate": "2000-01-07"}, "birthTime"),
        ({"birthDate": "2000-01-07", "birthTime": 1230}, "birthTime"),
    ],
)
def test_invalid_input(payload, field):
    res = client.post(URL, json=payload)
    assert res.status_code == 400
    error = res.json()["error"]
    assert (error["code"], error["field"]) == ("INVALID_INPUT", field)


@pytest.mark.parametrize("content", [b"", b"not json", b"[1]"])
def test_broken_body(content):
    res = client.post(URL, content=content)
    assert res.status_code == 400
    assert res.json()["error"]["field"] is None


def test_future_time_today_rejected():
    now = datetime(2026, 12, 28, 12, 0)
    parse_birth({"birthDate": "2026-12-28", "birthTime": "12:00"}, now)
    with pytest.raises(InvalidInput) as exc:
        parse_birth({"birthDate": "2026-12-28", "birthTime": "12:01"}, now)
    assert exc.value.field == "birthTime"
