"""요청·응답 형식 (README의 API 규격)."""

from typing import Annotated

from pydantic import BaseModel, StringConstraints

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Pillars(BaseModel):
    year: str
    month: str
    day: str
    hour: str


class Chart(BaseModel):
    targetYear: int
    targetGanji: str
    pillars: Pillars


class Reading(BaseModel):
    overview: Text
    career: Text
    wealth: Text
    relationships: Text
    action: Text


class FortuneResponse(BaseModel):
    chart: Chart
    reading: Reading
