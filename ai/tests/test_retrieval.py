import json
import random
import re

import pytest

from fortune.config import ROOT
from fortune.generator import assemble
from fortune.models import BRANCHES, GANJI, JARGON, STEMS, TOPICS, UNSUITABLE, Chart, Reading
from fortune.saju import BRANCH_PATTERNS, TEN_GODS, interpret, ten_god


def test_context_ranking_can_surface_every_note(index, example):
    # Synthetic feature combinations, not a set of real birth dates.
    rng = random.Random(2027)
    cycle = sorted(GANJI)
    remaining = {chunk.id for group in index.by_topic.values() for chunk in group.values()}
    for _ in range(8000):
        example["pillars"] = {k: rng.choice(cycle) for k in ("year", "month", "day", "hour")}
        results = index.search(interpret(Chart.model_validate(example)))
        remaining.difference_update(c.id for docs in results.values() for c in docs)
        if not remaining:
            break
    assert not remaining


def test_readme_matches_api(example, chart, explanations):
    text = (ROOT.parent / "README.md").read_text(encoding="utf-8")
    blocks = [json.loads(s) for s in re.findall(r"\x60{3}json\s+(.*?)\x60{3}", text, re.S)]
    response = next(d for d in blocks if "chart" in d)
    assert example == response["chart"]
    actual = Reading.model_validate(response["reading"]).model_dump()
    guide = (ROOT / "README.md").read_text(encoding="utf-8")
    assert all(value in guide for value in actual.values())
    for topic, reason in explanations.for_chart(chart).opening.items():
        assert actual[topic].split("\n\n")[0] == reason


def test_no_unmatched_birth_pillar_in_explanation(chart, explanations):
    before = explanations.for_chart(chart)
    assert "기묘" in before.opening["wealth"]
    assert "정축" in before.opening["overview"]
    chart.pillars.year = "병인"
    chart.pillars.month = "신묘"
    after = explanations.for_chart(chart)
    assert "기묘" not in after.opening["wealth"]
    assert "정축" not in after.opening["overview"]
    assert "신묘" in after.opening["career"]
    assert "다시 나타나요" not in after.opening["overview"]


def test_offline_scenes_cover_all_branches(explanations, chart, index):
    seen = {t: set() for t in TOPICS}
    for pair in sorted(GANJI):
        chart.pillars.day = chart.pillars.month = chart.pillars.hour = pair
        plan = explanations.for_chart(chart)
        ev = index.search(interpret(chart))
        assemble(plan, plan.scenes, ev["overview"][0].action)
        for topic, scene in plan.scenes.items():
            seen[topic].add(scene)
    assert [len(seen[t]) for t in TOPICS] == [10, 12, 12, 12]


def test_year_rule_and_reference_table(index):
    # 2027 stem 丁, main hidden stem of 未 = 己, in order 甲 through 癸.
    expected = [
        ("상관", "정재"),
        ("식신", "편재"),
        ("겁재", "상관"),
        ("비견", "식신"),
        ("정인", "겁재"),
        ("편인", "비견"),
        ("정관", "정인"),
        ("편관", "편인"),
        ("정재", "정관"),
        ("편재", "편관"),
    ]
    for stem, pair in zip(STEMS, expected, strict=True):
        assert (ten_god(stem, "정"), ten_god(stem, "기")) == pair
        basis = index.by_topic["overview"][f"annual:{stem}"].basis
        assert all(name in basis for name in pair)
        assert len({ten_god(stem, s) for s in STEMS}) == 10


def test_every_source_is_complete_and_plain(index):
    targets = {
        "days": GANJI,
        "annual": set(STEMS),
        "months": set(BRANCHES),
        "patterns": set(BRANCH_PATTERNS) | {"정임합"},
        "roles": {name for pair in TEN_GODS for name in pair},
    }
    chunks = [c for sector in index.by_topic.values() for c in sector.values()]
    assert index.size == 404 == len({c.id for c in chunks})
    for topic in TOPICS:
        for source, keys in targets.items():
            rows = [c for c in chunks if c.topic == topic and c.source == source]
            assert {c.key for c in rows} == keys
            assert len({c.text for c in rows}) == len(keys)
    assert len({c.action for c in chunks if c.action}) == 60
    for c in chunks:
        assert c.basis and c.version
        assert sum(v * v for v in c.vector.values()) == pytest.approx(1)
        assert not JARGON.search(c.text + " " + c.action)
        assert not UNSUITABLE.search(c.text + " " + c.action)


@pytest.mark.parametrize("day", sorted(GANJI))
def test_all_day_month_combinations(day, example, index, explanations):
    for month in sorted(GANJI):
        example["pillars"].update(day=day, month=month)
        chart = Chart.model_validate(example)
        ctx = interpret(chart)
        evidence = index.search(ctx)
        for topic, rows in evidence.items():
            assert len(rows) == 3
            assert [r.key for r in rows[:2]] == [day, day[0]]
            assert all(r.topic == topic for r in rows)
            if rows[2].source == "patterns":
                assert rows[2].key in ctx.patterns
        plan = explanations.for_chart(chart)
        reading = assemble(plan, plan.scenes, evidence["overview"][0].action)
        assert len(reading.action) <= 140
        assert day in reading.overview and "정미년" in reading.overview
        assert month in reading.career and day in reading.relationships
        assert chart.pillars.hour in reading.wealth
        for topic in TOPICS:
            reason, scene = getattr(reading, topic).split("\n\n")
            assert len(reason) >= 65 and len(scene) >= 70
            assert not JARGON.search(scene)


def test_third_source_changes_with_birth_hour(chart, index, explanations):
    before = index.search(interpret(chart))
    noon = explanations.for_chart(chart)
    assert before["wealth"][2].key == "오미합"
    chart.pillars.hour = "갑자"
    after = index.search(interpret(chart))
    midnight = explanations.for_chart(chart)
    assert before["wealth"][2].id != after["wealth"][2].id
    assert "경오" in noon.opening["wealth"] and "짝을 이루는" in noon.opening["wealth"]
    assert "경오" not in midnight.opening["wealth"] and "갑자" in midnight.opening["wealth"]
    assert "짝을 이루는" not in midnight.opening["wealth"]
    assert noon.scenes["wealth"] != midnight.scenes["wealth"]
    assert noon.opening["career"] == midnight.opening["career"]


@pytest.mark.parametrize(
    ("pair", "label"),
    [
        (("을해", "기묘"), "해묘미"),
        (("정사", "경오"), "사오미"),
        (("을축", "갑술"), "축술미"),
    ],
)
def test_three_branch_patterns_need_both_members(pair, label, example):
    example["pillars"].update(year=pair[0], month="경인", day="경신", hour="을유")
    assert label not in interpret(Chart.model_validate(example)).patterns
    example["pillars"]["hour"] = pair[1]
    assert interpret(Chart.model_validate(example)).patterns[label] == ["year", "hour"]


def test_stem_rule_and_branch_rule_use_distinct_positions(example):
    example["pillars"].update(year="임신", month="기미", day="병오", hour="임진")
    patterns = interpret(Chart.model_validate(example)).patterns
    assert patterns == {"정임합": ["year", "hour"], "오미합": ["day"], "미반복": ["month"]}
