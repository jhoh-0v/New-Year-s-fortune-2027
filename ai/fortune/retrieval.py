"""Exact applicability filters followed by cosine ranking over sparse domain tags."""

import csv
from collections import Counter
from dataclasses import dataclass
from math import hypot
from pathlib import Path

from .config import ROOT
from .errors import ServiceError
from .models import TOPICS
from .saju import BRANCH_PATTERNS, MAIN_STEM, Context, ten_god

VERSION = "2027.1"
# Field-specific priorities for the third, contextual citation. These are editorial
# weights, not strength estimates or claims about the importance of a pillar.
# Values for each topic: seasonal note, year, month, day, hour.
WEIGHTS = {
    "overview": (3.6, 1.0, 2.2, 3.1, 0.8),
    "career": (4.25, 1.2, 3.6, 0.5, 2.0),
    "wealth": (3.05, 1.0, 1.8, 0.7, 3.0),
    "relationships": (3.55, 2.0, 0.8, 3.5, 0.6),
}


@dataclass(frozen=True)
class Chunk:
    id: str
    source: str
    key: str
    topic: str
    basis: str
    text: str
    action: str
    vector: dict[str, float]
    version: str = VERSION


Evidence = dict[str, list[Chunk]]


def _vector(source: str, key: str) -> dict[str, float]:
    # A branch and a stem can have the same spelling (신). Keep their namespaces.
    tags = {f"{source}:{key}": 4.0}
    if source == "days":
        tags[f"annual:{key[0]}"] = 1
        tags[f"roles:{ten_god(key[0], MAIN_STEM[key[1]])}"] = 1
    elif source == "annual":
        for stem in ("정", "기"):
            tags[f"roles:{ten_god(key, stem)}"] = 1
    elif source == "months":
        tags[f"branch:{key}"] = 1
    elif source == "patterns":
        for branch in BRANCH_PATTERNS.get(key, ""):
            tags[f"branch:{branch}"] = 1
    norm = hypot(*tags.values())
    return {tag: value / norm for tag, value in tags.items()}


def _query(ctx: Context, topic: str) -> dict[str, float]:
    season, *weights = WEIGHTS[topic]
    priority = dict(zip(("year", "month", "day", "hour"), weights, strict=True))
    # A theme in the month's main hidden stem may also surface in a visible stem.
    if ctx.roles["month"][1] in {stem for stem, _ in ctx.roles.values()}:
        season += 0.9
    features = {
        f"days:{ctx.day}": 12.0,
        f"annual:{ctx.day[0]}": 10.0,
        f"months:{ctx.month_branch}": season,
        f"branch:{ctx.month_branch}": 1.0,
    }
    for pattern, positions in ctx.patterns.items():
        weight = max(priority[pos] for pos in positions)
        complete_group = len(BRANCH_PATTERNS.get(pattern, "")) == 2
        features[f"patterns:{pattern}"] = weight + (2.5 if complete_group else 1.4)
    occurrences = Counter(role for pair in ctx.roles.values() for role in pair)
    for position, roles in ctx.roles.items():
        for role in roles:
            if role == "본인":
                continue
            tag = f"roles:{role}"
            # A recurring theme can outrank a weak positional match. Bound the
            # boost so the day and annual sources always stay in the first two.
            boost = 0.5 * min(2, occurrences[role] - 1) + (0.45 if role in ctx.annual else 0)
            features[tag] = max(features.get(tag, 0), priority[position] + boost)
    return features


class Index:
    def __init__(self, chunks: list[Chunk]):
        self.by_topic = {topic: {} for topic in TOPICS}
        for chunk in chunks:
            group = self.by_topic[chunk.topic]
            tag = f"{chunk.source}:{chunk.key}"
            if tag in group:
                raise ValueError(f"Duplicate tag in {chunk.topic}: {tag}")
            group[tag] = chunk
        self.size = len(chunks)

    @classmethod
    def load(cls, directory: Path = ROOT / "data") -> "Index":
        chunks = []
        for source in ("days", "annual", "months", "patterns", "roles"):
            with (directory / f"{source}.tsv").open(encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f, delimiter="\t"):
                    if None in row or not all(row.values()):
                        raise ValueError(f"Incomplete row in {source}.tsv")
                    key = row["key"]
                    basis = row.get("basis") or (
                        f"{key}일주, 일지 본기 기준 {ten_god(key[0], MAIN_STEM[key[1]])}"
                    )
                    vector = _vector(source, key)
                    for topic in TOPICS:
                        chunks.append(
                            Chunk(
                                id=f"{source[0]}-{key}-{topic[0]}",
                                source=source,
                                key=key,
                                topic=topic,
                                basis=basis,
                                text=row[topic],
                                action=row.get("action", "") if topic == "overview" else "",
                                vector=vector,
                            )
                        )
        return cls(chunks)

    def search(self, ctx: Context) -> Evidence:
        evidence = {}
        for topic, group in self.by_topic.items():
            query = _query(ctx, topic)
            # Do not let a similar but incorrect day or annual note fill a data gap.
            if f"days:{ctx.day}" not in group or f"annual:{ctx.day[0]}" not in group:
                raise ServiceError("INSUFFICIENT_EVIDENCE")
            candidates = [group[tag] for tag in query if tag in group]

            def score(chunk: Chunk, query=query) -> float:
                # The query norm is identical for all candidates in this ranking.
                return sum(weight * query.get(term, 0) for term, weight in chunk.vector.items())

            evidence[topic] = sorted(candidates, key=score, reverse=True)[:3]
        return evidence
