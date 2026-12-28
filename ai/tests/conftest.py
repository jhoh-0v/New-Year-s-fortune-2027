import json

import pytest

from fortune.config import ROOT
from fortune.explanations import Explanations
from fortune.models import Chart
from fortune.retrieval import Index


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def example():
    return json.loads((ROOT / "example.json").read_bytes())


@pytest.fixture
def chart(example):
    return Chart.model_validate(example)


@pytest.fixture(scope="session")
def index():
    return Index.load()


@pytest.fixture(scope="session")
def explanations():
    return Explanations()
