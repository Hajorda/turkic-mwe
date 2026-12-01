"""Golden sentences per language (tests/golden/<lang>.tsv): must / must-not match.

Rows marked `known_error` are false matches we know about (from hand-checked samples);
they are expected to fail until the rules are fixed, so a fix shows up as XPASS."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from turkic_mwe import Finder

GOLDEN = Path(__file__).parent / "golden"
LEXICON = Path(__file__).parent / "fixtures" / "tr_lexicon_min.txt"


def _rows():
    for path in sorted(GOLDEN.glob("*.tsv")):
        lines = [x for x in path.read_text("utf-8").splitlines() if x and not x.startswith("#")]
        for n, raw in enumerate(csv.reader(lines, delimiter="\t")):
            row = raw + [""] * (5 - len(raw))
            yield pytest.param(
                path.stem,
                *row[:4],
                id=f"{path.stem}-{n}-{row[0][:20]}",
                marks=[pytest.mark.xfail(strict=True)] if row[2] == "known_error" else [],
            )


@pytest.mark.parametrize("lang,expression,sentence,expect,matched", list(_rows()))
def test_golden(lang, expression, sentence, expect, matched):
    finder = Finder(lang, [expression], lexicon=LEXICON if lang == "tr" else None)
    assert not finder.skipped, finder.skipped
    hits = finder.find(sentence)
    if expect == "yes":
        assert [h.matched for h in hits] == [matched]
    else:  # "no" and "known_error" (which must not match once fixed)
        assert hits == []
