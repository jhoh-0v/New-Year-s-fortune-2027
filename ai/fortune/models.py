"""Backend contract and the additional evidence required from the generator."""

import re
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationInfo,
    field_validator,
)

STEMS = "갑을병정무기경신임계"
BRANCHES = "자축인묘진사오미신유술해"
GANJI = frozenset(STEMS[i % 10] + BRANCHES[i % 12] for i in range(60))
TOPICS = ("overview", "career", "wealth", "relationships")


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Pillars(StrictModel):
    year: str
    month: str
    day: str
    hour: str

    @field_validator("*")
    @classmethod
    def valid_ganji(cls, value: str) -> str:
        if value not in GANJI:
            raise ValueError("유효한 육십갑자가 필요합니다.")
        return value


class Chart(StrictModel):
    targetYear: int = Field(ge=2027, le=2027)
    targetGanji: Literal["정미"]
    pillars: Pillars


Paragraph = Annotated[str, StringConstraints(strip_whitespace=True, min_length=70, max_length=260)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=120, max_length=550)]
Action = Annotated[str, StringConstraints(strip_whitespace=True, min_length=12, max_length=140)]

# Technical names are explained by the server. The generated follow-up
# should stay in everyday Korean. Keep durations like "3일간" and "일주일간".
JARGON = re.compile(
    r"[\u3400-\u9fff]|일주(?!일)|(?<!\d)(?<!일주)일간|월지|명식|원국|정미년|사주|천간|지장간|십성|"
    r"용신|격국|오행|합충|축미충|오미합|자미해|미술파|삼합|삼형|육합|정임합|"
    r"(?<![가-힣])(?:비견|겁재|식신|상관|편재|정재|편관|정관|편인|정인)"
    r"(?=이|가|은|는|과|으로|의|도|을|를|\s|$)"
)
UNSUITABLE = re.compile(
    r"[<>\x00-\x1f\x60]|https?://|\*\*|[dampr]-[가-힣]+-[ocwr]|"
    r"무조건|반드시|100\s*%|(?:수익|원금|이익).{0,6}보장|확정\s*수익|질병|"
    r"사망|교통사고|대출받|매수하|매도하|\b(?!2027년)(?:19|20)\d{2}년"
)


def check_sentences(value: str, minimum: int, maximum: int) -> None:
    if not re.search("[가-힣]", value) or UNSUITABLE.search(value):
        raise ValueError("풀이에 사용할 수 없는 표현입니다.")
    sentences = [s.strip() for s in re.split(r"[.!?。！？]+(?:\s+|$)", value) if s.strip()]
    if not minimum <= len(sentences) <= maximum:
        raise ValueError("분량을 확인해 주세요.")


class Reading(StrictModel):
    overview: Text
    career: Text
    wealth: Text
    relationships: Text
    action: Action

    @field_validator("*")
    @classmethod
    def plain_korean(cls, value: str, info: ValidationInfo) -> str:
        if info.field_name == "action":
            body = value
            check_sentences(body, 1, 2)
        else:
            reason, body = value.split("\n\n")
            check_sentences(reason, 2, 5)
            check_sentences(body, 2, 5)
            if info.field_name == "overview" and "2027년" not in reason:
                raise ValueError("총운에 대상 연도가 필요합니다.")
        if JARGON.search(body):
            raise ValueError("전문 용어를 풀어 써 주세요.")
        return value


class CitedText(StrictModel):
    text: Paragraph
    chunkIds: list[str] = Field(min_length=2, max_length=3)


class Draft(StrictModel):
    overview: CitedText
    career: CitedText
    wealth: CitedText
    relationships: CitedText
    action: Action
