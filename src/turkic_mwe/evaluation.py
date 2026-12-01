"""Measure precision by hand: sample hits into a sheet, mark them, score the sheet.

    sample(hits, n=300) -> rows      write with write_sheet(rows, "check.csv")
    (a person fills the `correct` column: y / n / ? for each row)
    score("check.csv") -> {"precision": .., "low": .., "high": .., ...}

The interval is the Wilson score interval (95%), which behaves well for small samples and
for precision near 0 or 1. Rows marked '?' are left out and counted separately.
"""

from __future__ import annotations

import csv
import math
import random
from collections import Counter
from collections.abc import Iterable
from pathlib import Path

from .hit import Hit

COLUMNS = ["id", "expression", "matched", "sentence", "score", "correct", "note"]
YES, NO, UNSURE = {"y", "yes", "1", "true", "+"}, {"n", "no", "0", "false", "-"}, {"?", "u"}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for k successes out of n."""
    if n == 0:
        return 0.0, 1.0
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def sample(
    hits: Iterable[Hit], n: int = 300, seed: int = 13, per_expression: int = 1
) -> list[dict[str, str]]:
    """Random hits for checking, at most `per_expression` per expression (so a few very
    frequent expressions cannot dominate the estimate)."""
    by_expr: dict[str, list[Hit]] = {}
    for h in hits:
        by_expr.setdefault(h.expression, []).append(h)
    rng = random.Random(seed)
    pool: list[Hit] = []
    for hs in by_expr.values():
        pool += rng.sample(hs, min(per_expression, len(hs)))
    rng.shuffle(pool)
    rows = []
    for i, h in enumerate(pool[:n], 1):
        marked = h.sentence
        off = h.sentence_span[0]
        for x, y in sorted(h.spans, reverse=True):
            a, b = x - off, y - off
            marked = marked[:a] + "[" + marked[a:b] + "]" + marked[b:]
        rows.append(
            {
                "id": str(i),
                "expression": h.expression,
                "matched": h.matched,
                "sentence": marked,
                "score": f"{h.score:.2f}",
                "correct": "",
                "note": "",
            }
        )
    return rows


def write_sheet(rows: list[dict[str, str]], path: str | Path) -> Path:
    p = Path(path)
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    return p


def score(path: str | Path) -> dict[str, float | int]:
    """Precision of a filled sheet with its 95% Wilson interval."""
    marks: Counter[str] = Counter()
    with Path(path).open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            v = (row.get("correct") or "").strip().lower()
            marks[
                "yes" if v in YES else "no" if v in NO else "unsure" if v in UNSURE else "blank"
            ] += 1
    judged = marks["yes"] + marks["no"]
    low, high = wilson(marks["yes"], judged)
    return {
        "judged": judged,
        "correct": marks["yes"],
        "wrong": marks["no"],
        "unsure": marks["unsure"],
        "blank": marks["blank"],
        "precision": round(marks["yes"] / judged, 4) if judged else 0.0,
        "low": round(low, 4),
        "high": round(high, 4),
    }
