"""Uzbek rules and folding (ported from turkic-idioms tests/test_uz.py)."""

from __future__ import annotations

from turkic_mwe.languages.uz import PrefixRule, Uzbek, WholeRule, word_rules

UZ = Uzbek()


def test_short_stem_not_prefix_of_long_word():
    assert PrefixRule("oz").matches("ozib") and not PrefixRule("oz").matches("ozodlik")
    assert WholeRule("ish").matches("ishimizga") and not WholeRule("ish").matches("ishlab")


def test_word_rules():
    rules, bare = word_rules(["ishi", "tushdi"])
    assert bare == ["ishi", "tush"] and isinstance(rules[0], WholeRule)


def test_every_apostrophe_form_folds_the_same():
    forms = ["koʻz", "ko'z", "ko’z", "ko‘z", "ko`z", "ko´z", "koʼz"]
    assert {UZ.fold(f).text for f in forms} == {"ko'z"}


def test_cyrillic_e_after_vowel_and_word_start():
    assert UZ.fold("ерга").text == "yerga"
    assert UZ.fold("келди").text == "keldi"
    assert UZ.fold("оила ер").text == "oila yer"


def test_cyrillic_lookalikes_inside_latin_words():
    assert UZ.fold("hеch").text == "hech"  # Cyrillic е inside a Latin word


def test_key_keeps_word_apostrophes_drops_quotes():
    assert UZ.key("'Koʻz tashlamoq'") == "ko'z tashlamoq"
