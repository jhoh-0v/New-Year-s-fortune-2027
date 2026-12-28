"""Join exact chart explanations to the ranked notes before asking Jitda for examples."""

import csv
from dataclasses import dataclass
from pathlib import Path

from .config import ROOT
from .models import BRANCHES, GANJI, STEMS, TOPICS, Chart
from .saju import MAIN_STEM


def _table(path: Path, keys: set[str] | frozenset[str], fields: tuple[str, ...]):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    if len(rows) != len(keys) or {row["key"] for row in rows} != keys:
        raise ValueError(f"Missing, unknown or duplicate keys in {path.name}")
    if any(not (row.get(field) or "").strip() for row in rows for field in fields):
        raise ValueError(f"Missing explanation in {path.name}")
    return {row["key"]: row for row in rows}


@dataclass(frozen=True)
class Plan:
    opening: dict[str, str]
    scenes: dict[str, str]


def _year_link(chart: Chart) -> str:
    """Mention a repeated character only in a position where it actually occurs."""
    p = chart.pillars
    stem, branch = chart.targetGanji
    for label, pillar in (("해", p.year), ("달", p.month), ("시각", p.hour)):
        if pillar[0] == stem:
            return (
                f"{chart.targetYear}년은 {chart.targetGanji}년으로, "
                f"태어난 {label} ‘{pillar}’의 첫 글자 ‘{stem}’이 다시 나타나요."
            )
    if p.year[1] == branch:
        return (
            f"{chart.targetYear}년은 {chart.targetGanji}년으로, "
            f"태어난 해 ‘{p.year}’와 끝 글자 ‘{branch}’가 같아요."
        )
    return f"{chart.targetYear}년은 {chart.targetGanji}년이에요."


class Explanations:
    """The same chart must have the same explanation, including in offline mode."""

    def __init__(self, directory: Path = ROOT / "data"):
        self.days = _table(directory / "portraits.tsv", GANJI, ("image",))
        self.years = _table(directory / "year_readings.tsv", set(STEMS), (*TOPICS, "scene"))
        fields = tuple(name for t in TOPICS[1:] for name in (t, t + "Scene"))
        self.branches = _table(directory / "branch_readings.tsv", set(BRANCHES), fields)

    def for_chart(self, chart: Chart) -> Plan:
        p = chart.pillars
        # The annual comparison is relative to the day stem, even when the
        # supporting seasonal image comes from a different pillar.
        annual = self.years[p.day[0]]
        portrait = self.days[p.day]["image"]
        notes = {
            "career": self.branches[p.month[1]],
            "wealth": self.branches[p.hour[1]],
            "relationships": self.branches[p.day[1]],
        }
        # 未 contains several stems. Only its principal one is used for the
        # annual resource note, matching interpret() and the editorial table.
        main = MAIN_STEM[chart.targetGanji[1]]
        recurring = ""
        if p.year[0] == main:
            recurring = (
                f"태어난 해 ‘{p.year}’에도 같은 흙이 있어 평소 돈을 다루던 습관이 더 선명해져요. "
            )
        opening = {
            "overview": (
                f"태어난 날을 나타내는 {p.day}일주는 {portrait} "
                f"{_year_link(chart)} {annual['overview']}"
            ),
            "career": f"태어난 달 ‘{p.month}’의 {notes['career']['career']} {annual['career']}",
            "wealth": (
                f"{annual['wealth']} {recurring}"
                f"태어난 시각을 나타내는 ‘{p.hour}’의 {notes['wealth']['wealth']}"
            ),
            "relationships": (
                f"가까운 관계를 볼 때는 태어난 날 ‘{p.day}’의 두 번째 글자를 살펴요. "
                f"{notes['relationships']['relationships']} {annual['relationships']}"
            ),
        }
        scenes = {"overview": annual["scene"]}
        for topic, row in notes.items():
            scenes[topic] = row[topic + "Scene"]
        return Plan(opening, scenes)
