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


def test_two_word_gap_only_touches_two_word_expressions():
    # 'göz ağrınızın kesildiğini' is not 'göz kesilmek' (found in turkic-idioms, 2026-12-02)
    s = "12 saat sonra göz ağrınızın kesildiğini hissedersiniz."
    assert Finder("tr", ["göz kesilmek"], min_letters=0).find(s)  # default: one word between
    f = Finder("tr", ["göz kesilmek"], min_letters=0, two_word_gap=0)
    assert f.find(s) == []
    assert f.find("Gözü kesildi.")  # written together still matches
    at = Finder("tr", ["at gibi"], min_letters=0, two_word_gap=0)  # 'just as it could be a horse'
    assert at.find("At olabileceği gibi bir ayı da olabilir.") == []
    assert at.find("Adam at gibi güçlüydü.")
    three = Finder("tr", ["etekleri zil çalmak"], two_word_gap=0)  # three words: unchanged
    assert three.find("Etekleri bugün zil çaldı.")
    with pytest.raises(ValueError, match="two_word_gap"):
        Finder("tr", ["göz atmak"], two_word_gap=-1)
