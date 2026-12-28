"""요청·응답 형식 (README의 API 규격)."""

from pydantic import BaseModel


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
    overview: str
    career: str
    wealth: str
    relationships: str
    action: str


class FortuneResponse(BaseModel):
    chart: Chart
    reading: Reading
