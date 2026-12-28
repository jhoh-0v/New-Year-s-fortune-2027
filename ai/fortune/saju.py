"""해석에 쓰는 관계만 계산한다. 생일로 네 기둥을 다시 산출하지 않는다."""

from dataclasses import dataclass

from .models import BRANCHES, STEMS, Chart

# 지지는 지장간의 본기만 쓴다. 미(未)의 본기는 기(己).
MAIN_STEM = dict(zip(BRANCHES, "계기갑을무병정기경신무임", strict=True))
TEN_GODS = (
    ("비견", "겁재"),  # 같은 오행
    ("식신", "상관"),  # 내가 생함
    ("편재", "정재"),  # 내가 극함
    ("편관", "정관"),  # 나를 극함
    ("편인", "정인"),  # 나를 생함
)
# 정미년을 더했을 때 필요한 원국 글자들. 두 글자 조건은 둘 다 있어야 한다.
BRANCH_PATTERNS = {
    "축미충": "축",
    "오미합": "오",
    "자미해": "자",
    "미술파": "술",
    "해묘미": "해묘",
    "사오미": "사오",
    "축술미": "축술",
    "미반복": "미",
}


def ten_god(day_stem: str, other_stem: str) -> str:
    day, other = STEMS.index(day_stem), STEMS.index(other_stem)
    element_distance = (other // 2 - day // 2) % 5
    return TEN_GODS[element_distance][(day + other) % 2]


@dataclass(frozen=True)
class Context:
    day: str
    month_branch: str
    annual: tuple[str, str]
    roles: dict[str, tuple[str, str]]
    patterns: dict[str, list[str]]


def interpret(chart: Chart) -> Context:
    pillars = chart.pillars.model_dump()
    day = chart.pillars.day
    roles = {
        name: (
            ten_god(day[0], stem) if name != "day" else "본인",
            ten_god(day[0], MAIN_STEM[branch]),
        )
        for name, (stem, branch) in pillars.items()
    }
    branches = {pair[1] for pair in pillars.values()}
    patterns = {
        pattern: [position for position, pair in pillars.items() if pair[1] in required]
        for pattern, required in BRANCH_PATTERNS.items()
        if branches.issuperset(required)
    }
    matching = [position for position, pair in pillars.items() if pair[0] == "임"]
    if matching:
        patterns["정임합"] = matching

    stem, branch = chart.targetGanji
    return Context(
        day,
        chart.pillars.month[1],
        (ten_god(day[0], stem), ten_god(day[0], MAIN_STEM[branch])),
        roles,
        patterns,
    )
