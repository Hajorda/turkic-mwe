"""Azerbaijani rules and text folding (ported from turkic-idioms tests/test_az.py)."""

from __future__ import annotations

import pytest

from turkic_mwe.languages.az import Azerbaijani, NounRule, VerbRule, noun_bases, word_rules

AZ = Azerbaijani()


@pytest.mark.parametrize(
    ("rule", "token", "ok"),
    [
        (NounRule("göz"), "gözünə", True),
        (NounRule("göz"), "gözlədi", False),
        (NounRule("ayaq"), "ayağı", True),
        (NounRule("çörək"), "çörəyi", True),
        (NounRule("ayağı"), "ayağını", True),
        (NounRule("ayağı"), "ayaqlarım", True),
        (NounRule("qəlbi"), "qəlbində", True),
        (NounRule("yaralı"), "yaralar", False),
        (NounRule("sparta"), "spartak", False),
        (VerbRule("böyü"), "böyük", False),
        (VerbRule("at"), "atəşkəslər", False),
        (VerbRule("tap"), "tapdılar", True),
        (VerbRule("gör"), "görə", False),
    ],
)
def test_rules(rule, token, ok):
    assert rule.matches(token) is ok


def test_word_rules_kinds():
    rules = word_rules(["göz", "atmaq"])
    assert isinstance(rules[0], NounRule) and isinstance(rules[1], VerbRule)
    assert rules[1].stem == "at"


def test_noun_bases():
    assert noun_bases("ayağı") == ["ayağı", "ayağ", "ayaq"]


def test_fold_keeps_offsets_and_fixes_letters():
    text = "Divanә ǝtmәk İSTƏDİ"
    f = AZ.fold(text)
    assert f.text == "divanə ətmək istədi"
    assert len(f.starts) == len(f.text)


def test_cyrillic_is_transliterated_with_offsets():
    text = "Мән ҝөз атдым"
    f = AZ.fold(text)
    assert f.text == "mən göz atdım"
    a = f.text.index("göz")
    assert text[slice(*f.span(a, a + 3))] == "ҝөз"


def test_key_removes_apostrophes_and_hyphens():
    assert AZ.key("Abır-həya saxla'maq") == "abır həya saxlamaq"


def test_compile_refuses_unspecific_forms():
    assert AZ.compile(["bir", "göz"]).reason == "only function words"
    assert AZ.compile(["göz", "atmaq"], min_letters=7).reason == "too short to be specific"
    assert AZ.compile(["göz", "atmaq"], min_letters=5).rules is not None
    assert AZ.compile(["göz"]).reason == "one word"
