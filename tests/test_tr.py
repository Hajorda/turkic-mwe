"""Turkish word rules, ported from turkic-idioms tests/test_tr_corpus.py."""

from __future__ import annotations

import pytest

from turkic_mwe.engine import Matcher, Pattern, gaps_for, match_at
from turkic_mwe.languages.tr import load_lexicon, word_rule

from .conftest import TR_LEXICON

LEX = load_lexicon(TR_LEXICON)
CASES = [
    ("atmak", True, "attı", True),
    ("atmak", True, "atıyorum", True),
    ("atmak", True, "atabilir", True),
    ("atmak", True, "atmadı", True),
    ("atmak", True, "attırdı", True),
    ("atmak", True, "ateş", False),
    ("atmak", True, "atlet", False),
    ("almak", True, "almış", True),
    ("etmek", True, "ediyor", True),
    ("etmek", True, "etkili", False),
    ("gitmek", True, "gidiyor", True),
    ("demek", True, "diyor", True),
    ("demek", True, "demokrasi", False),
    ("yemek", True, "yiyor", True),
    ("gözüne", False, "gözüme", True),
    ("göz", False, "gözden", False),
    ("ağzını", False, "ağzımı", True),
    ("burun", False, "burnu", True),
    ("akıl", False, "aklı", True),
    ("kitap", False, "kitabı", True),
    ("belalar", False, "belasız", False),
    ("belalar", False, "belalı", False),
    ("belalar", False, "belaları", True),
    ("hava", False, "havai", False),
    ("hava", False, "havası", True),
    ("hava", False, "havayı", True),
    ("ayak", False, "ayağı", True),
    ("yürek", False, "yüreği", True),
    ("yürek", False, "yüreğine", False),
    ("el", False, "ellerini", True),
    ("el", False, "elde", False),
    ("göz", False, "gözlük", False),
    ("göz", False, "gözlükçü", False),
    ("el", False, "elma", False),
    ("el", False, "elektrik", False),
    ("baş", False, "başkan", False),
    ("kan", False, "kanal", False),
    ("ayak", False, "ayakkabı", False),
    ("sonuç", False, "sonuçlandırdı", False),
    ("ortada", False, "orta", False),
    ("ortada", False, "ortada", True),
    ("havada", False, "hava", False),
    ("havada", False, "havada", True),
    ("araya", False, "arasında", False),
    ("araya", False, "araya", True),
    ("yol", False, "yolunda", False),
    ("el", False, "elini", True),
    ("göz", False, "gözünü", True),
    ("gözüne", False, "gözünde", False),
    ("kulaklarına", False, "kulaklarıma", True),
    ("alaya", False, "alanı", False),
    ("alaya", False, "alaya", True),
    ("fora", False, "foruma", False),
    ("gelmek", True, "gelişmiştir", False),
    ("gelmek", True, "gelince", True),
    ("almak", True, "altındaki", False),
    ("almak", True, "aldığı", True),
    ("almak", True, "aldılar", True),
    ("atmak", True, "attık", True),
    ("atmak", True, "attıysa", True),
    ("etmek", True, "ettiniz", True),
]


@pytest.mark.parametrize(("word", "last", "token", "expected"), CASES)
def test_word_rule(word, last, token, expected):
    rule = word_rule(word, last, LEX)
    assert rule is not None and rule.matches(token) is expected


def test_without_lexicon_a_heuristic_is_used_and_warned():
    with pytest.warns(UserWarning, match="lexicon"):
        empty = load_lexicon(None)
    rule = word_rule("gözüne", False, empty)
    assert rule is not None and rule.matches("gözüne")


def test_lexicon_from_iterable_is_lowercased():
    assert load_lexicon(["Göz", "IŞIK"]) == frozenset({"göz", "ışık"})


def _patterns(*forms):
    out = []
    for f in forms:
        words = f.split()
        rules = [word_rule(w, i == len(words) - 1, LEX) for i, w in enumerate(words)]
        out.append(Pattern(f, f, tuple(rules), gaps_for(len(words), set(), None)))
    return out


def test_indexed_matcher_equals_reference():
    """Matcher (indexed, cached) finds exactly what the plain match_at scan finds."""
    pats = _patterns(
        "göz atmak",
        "göze girmek",
        "gözüne girmek",
        "el atmak",
        "ağız açmak",
        "bir göz atmak",
        "etekleri zil çalmak",
        "ağzı kulaklarına varmak",
        "göz göre göre",
        "bir el atmak",
    )
    words = (
        "bugün bir göz attım sonra bir el attı ve gözüme girdi göz göre göre ağzını açtı "
        "etekleri zil çalıyordu ağzı hep kulaklarına varıyordu el bir de attı"
    ).split()
    slow = {
        (pid, tuple(idx))
        for pid, p in enumerate(pats)
        for i in range(len(words))
        if (idx := match_at(words, i, p))
    }
    assert slow and {(pid, tuple(idx)) for pid, idx in Matcher(pats).find(words)} == slow


@pytest.mark.parametrize(
    ("word", "token", "expected"),
    [
        ("vermek", "vermiyor", True),
        ("vermek", "versinler", True),
        ("vermek", "verdiklerini", True),
        ("almak", "aldıktan", True),
        ("almak", "alamıyor", True),
        ("oynamak", "oynuyor", True),
        ("sağlamak", "sağlıyor", True),
        ("anlamak", "anlıyorum", True),
        ("oynamak", "oynak", False),
        ("almak", "altındaki", False),
        ("almak", "alıcı", False),
    ],
)
def test_verb_endings_found_by_parseme_recall(word, token, expected):
    rule = word_rule(word, True, LEX)
    assert rule is not None and rule.matches(token) is expected
