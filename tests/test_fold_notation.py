"""Offsets survive folding; dictionary notation expands as documented."""

from __future__ import annotations

import unicodedata

from hypothesis import given, settings
from hypothesis import strategies as st

from turkic_mwe import Finder, expand_notation
from turkic_mwe.fold import fold
from turkic_mwe.languages import get_language


def test_decomposed_input_maps_back():
    text = unicodedata.normalize("NFD", "Gözünü dikti")  # ö, ü as two code points each
    f = get_language("tr", lexicon=[]).fold(text)
    assert f.text == "gözünü dikti"
    assert text[slice(*f.span(0, 6))] == text[: len(text) - len(" dikti")]


def test_multi_char_replacement():
    f = fold("ш" + "o", lambda c, t, i: {"ш": "sh"}.get(c, c))  # Cyrillic ш + Latin o
    assert f.text == "sho" and f.span(0, 2) == (0, 1) and f.span(2, 3) == (1, 2)


LETTERS = "aəbcçdeəfgğhxıijkqlmnoöprsştuüvyzAƏÇĞIİÖŞÜ 'ʻ’`-.,!?\n"


@settings(max_examples=200, deadline=None)
@given(st.text(alphabet=LETTERS, max_size=60))
def test_hits_point_at_their_words(noise):
    """Whatever surrounds it, a hit's spans cover exactly the matched words."""
    finder = Finder("az", ["göz atmaq"])
    text = f"{noise} O, kitaba göz atdı. {noise}"
    for hit in finder.find(text):
        assert all(0 <= a < b <= len(text) for a, b in hit.spans)
        assert [text[a:b].lower() for a, b in hit.spans][-1].startswith("at")
        assert hit.sentence in text


@settings(max_examples=200, deadline=None)
@given(st.text(max_size=80))
def test_fold_is_total_and_aligned(text):
    for code in ("tr", "az", "uz"):
        f = get_language(code, lexicon=[]).fold(text)
        assert len(f.starts) == len(f.ends) == len(f.text)
        assert all(0 <= a <= b <= len(text) for a, b in zip(f.starts, f.ends, strict=True))


def test_notation_alternatives_and_optional_words():
    assert expand_notation("aba altından sopa (veya değnek) göstermek", ("veya",)) == {
        "aba altından sopa göstermek",
        "aba altından değnek göstermek",
    }
    forms = expand_notation("(birine) gün doğmak", ("veya",))
    assert forms == {"gün doğmak", "birine gün doğmak"}


def test_notation_inword_optional_and_slash_and_slot():
    assert expand_notation("ol(ma)maq istəmək", ()) == {"olmaq istəmək", "olmamaq istəmək"}
    assert expand_notation("bad olmoq/ bad yemoq", ()) == {"bad olmoq", "bad yemoq"}
    assert expand_notation("birinin ... çalmak", ()) == {"birinin … çalmak"}
