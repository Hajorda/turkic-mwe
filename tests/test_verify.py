"""The Apertium check, with a fake analyser (no hfst or GPL data needed in tests)."""

from __future__ import annotations

import pytest

from turkic_mwe import Finder
from turkic_mwe.languages.az import NounRule, VerbRule
from turkic_mwe.languages.tr import TurkishRule
from turkic_mwe.verify import ApertiumVerifier, analyser_path, parse


class FakeFST:
    def __init__(self, table):
        self.table = table

    def lookup(self, word):
        return [(a, 0.0) for a in self.table.get(word, [])]


def _verifier(lang, table):
    v = ApertiumVerifier()
    v._fst[lang] = FakeFST(table)
    return v


def test_parse():
    assert parse("ye<v><tv><past><p3><sg>") == ("ye", frozenset({"v", "tv", "past", "p3", "sg"}))
    assert parse("ol<v><iv><ger1><nom>+i<cop><past>")[0] == "ol"


def test_lemma_checks_allow_voice_and_negation_only():
    assert VerbRule("tutul").lemma_ok("tut") and VerbRule("olma").lemma_ok("ol")
    assert not VerbRule("qal").lemma_ok("qalx")
    assert NounRule("ayağını").lemma_ok("ayak")  # analyser writes k for q
    assert TurkishRule(frozenset({"getireme"}), "verb", "any").lemma_ok("getir")
    assert not TurkishRule(frozenset({"kal"}), "verb", "any").lemma_ok("kaldır")


SENT = "O, mənə ilham verdi."


@pytest.mark.parametrize(
    ("analyses", "verified"),
    [
        ({"verdi": ["ver<v><tv><past><p3><sg>"], "ilham": ["ilham<n><nom>"]}, True),
        ({"verdi": ["verdi<n><nom>"]}, False),  # only a noun reading: not the verb ver-
        ({}, None),  # the analyser knows neither word: no verdict
    ],
)
def test_verify_confirms_rejects_or_abstains(analyses, verified):
    (h,) = Finder("az", ["ilham vermək"], verifier=_verifier("az", analyses)).find(SENT)
    assert h.verified is verified
    assert (h.score >= 0.9) if verified else (h.score < 0.3 if verified is False else True)


def test_missing_analyser_says_how_to_get_it(tmp_path):
    v = ApertiumVerifier(tmp_path)
    with pytest.raises(FileNotFoundError, match="download"):
        v._analyser("az")
    assert analyser_path("tr", tmp_path).name == "tur.automorf.hfst"
