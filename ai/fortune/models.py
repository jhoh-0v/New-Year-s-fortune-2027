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


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=6, max_length=100)]
Action = Annotated[str, StringConstraints(strip_whitespace=True, min_length=6, max_length=60)]

# Keep the technical vocabulary in the evidence, including when the model
# echoes a label with a Korean particle. "일주일" is a normal expression.
JARGON = re.compile(
    r"[\u3400-\u9fff]|일주(?!일)|일간|월지|명식|원국|정미년|사주|천간|지장간|십성|"
    r"용신|격국|오행|합충|축미충|오미합|자미해|미술파|삼합|삼형|육합|정임합|"
    r"(?<![가-힣])(?:비견|겁재|식신|상관|편재|정재|편관|정관|편인|정인)"
    r"(?=이|가|은|는|과|으로|의|도|을|를|\s|$)"
)
UNSUITABLE = re.compile(
    r"[<>\x00-\x1f\x60]|https?://|\*\*|[dampr]-[가-힣]+-[ocwr]|"
    r"무조건|반드시|100\s*%|(?:수익|원금|이익).{0,6}보장|확정\s*수익|질병|"
    r"사망|교통사고|대출받|매수하|매도하|(?:19|20)(?!27년)\d{2}년"
)


class Reading(StrictModel):
    overview: Text
    career: Text
    wealth: Text
    relationships: Text
    action: Action

    @field_validator("*")
    @classmethod
    def plain_korean(cls, value: str, info: ValidationInfo) -> str:
        if not re.search("[가-힣]", value) or JARGON.search(value) or UNSUITABLE.search(value):
            raise ValueError("풀이에 사용할 수 없는 표현입니다.")
        limit = 1 if info.field_name == "action" else 2
        sentences = [s.strip() for s in re.split(r"[.!?。！？]+(?:\s+|$)", value) if s.strip()]
        if len(sentences) > limit:
            raise ValueError("한 번에 읽기 어려운 문장 수입니다.")
        if info.field_name == "overview" and "2027" not in value and "올해" not in value:
            raise ValueError("대상 연도와 관련된 총운이 필요합니다.")
        return value


class CitedText(StrictModel):
    text: Text
    chunkIds: list[str] = Field(min_length=1, max_length=3)


class Draft(StrictModel):
    overview: CitedText
    career: CitedText
    wealth: CitedText
    relationships: CitedText
    action: Action
