"""Regressions from the independent review (0.1.1)."""

import warnings

import pytest

from turkic_mwe import Finder, expand_notation


def test_str_expressions_is_an_error():
    with pytest.raises(TypeError):
        Finder("az", "göz atmaq")  # type: ignore[arg-type]


def test_truncated_notation_is_reported():
    with pytest.warns(UserWarning, match="notation forms"):
        f = Finder("az", ["a (b) c (d) e (f) g (h) i (j) k (l) m (n) o (p) q (r)"])
    assert f.truncated


def test_three_way_slash():
    assert expand_notation("su/ ateş/ toprak olmak", ()) == {
        "su olmak",
        "ateş olmak",
        "toprak olmak",
    }


def test_no_duplicate_hits_for_one_expression():
    f = Finder("az", ["göz (yaxud nəzər) atmaq"])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hits = f.find("O, göz atdı.")
    assert len(hits) == 1


def test_long_sentence_is_windowed():
    f = Finder("az", ["göz atmaq"])
    hits = f.find("söz " * 400 + "göz atdı " + "söz " * 400)
    assert hits and len(hits[0].sentence) < 700
