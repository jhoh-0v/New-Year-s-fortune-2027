import pytest

from app.rate_limit import limiter


@pytest.fixture(autouse=True)
def reset_rate_limit():
    limiter.reset()
