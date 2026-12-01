"""What a language pack provides (one module per language in this package).

A pack has two halves:
- **text**: `fold` (input text -> lowercase canonical Latin, with offsets), `key`
  (dictionary expression -> plain words), notation or-words, the token pattern;
- **rules**: `compile` turns the words of one expression into `WordRule`s that say which
  text tokens count as a form of each word ('göz' ~ 'gözünü', not 'gözlük').
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass

from ..fold import Folded


class WordRule(ABC):
    """Accepts the text tokens that are forms of one idiom word."""

    @property
    @abstractmethod
    def prefixes(self) -> frozenset[str]:
        """Every matching token starts with one of these (2-3 letters); used for indexing."""

    @abstractmethod
    def matches(self, token: str) -> bool:
        """Is this (folded) token a form of the word?"""

    @abstractmethod
    def describe(self) -> str:
        """Human-readable rule, for `Finder.explain` and `Hit.why`."""

    @property
    def kind(self) -> str:
        """'verb', 'noun' or 'other' (used by a morphology check)."""
        return "other"

    def lemma_ok(self, lemma: str) -> bool:
        """Could a morphological analyser's lemma belong to this word? (verify stage)"""
        return True

    def verb_stems(self) -> frozenset[str]:
        """For verb rules: the dictionary stems (used to tell voice changes apart)."""
        return frozenset()

    def signature(self) -> tuple[object, ...]:
        """Equal signatures = same rule (shared work in the matcher)."""
        return (type(self).__name__, self.describe())


def index_prefixes(stems: frozenset[str] | set[str]) -> frozenset[str]:
    return frozenset(s[:3] if len(s) >= 3 else s for s in stems if s)


_VOWELS = set("aeıioöuüə")


class SameVoice(WordRule):
    """Wraps a verb rule so it refuses *causative* forms of the dictionary verb ('atmak' not
    'attırdı'; 'ele geçmek' not 'ele geçirmek'): a causative is usually another idiom, while
    the passive of an idiom is still the idiom ('dikkat edildi'), so passives stay allowed
    (measured, docs/quality.md). Only unambiguous suffixes are used (`change`); -Ir/-Ar
    causatives look like the aorist and are left to the morphology check (caus tag)."""

    same_voice = True

    def __init__(self, inner: WordRule, change: re.Pattern[str]):
        self.inner, self.change = inner, change

    @property
    def prefixes(self) -> frozenset[str]:
        return self.inner.prefixes

    @property
    def kind(self) -> str:
        return self.inner.kind

    def lemma_ok(self, lemma: str) -> bool:
        return self.inner.lemma_ok(lemma)

    def verb_stems(self) -> frozenset[str]:
        return self.inner.verb_stems()

    def matches(self, token: str) -> bool:
        if not self.inner.matches(token):
            return False
        for stem in sorted(self.inner.verb_stems(), key=len, reverse=True):
            if token.startswith(stem):
                rest = token[len(stem) :]
                causative_t = stem[-1:] in _VOWELS and rest.startswith("t")  # oku-t, anla-t
                return not (self.change.match(rest) or causative_t)
        return True

    def describe(self) -> str:
        return self.inner.describe() + ", same voice"


@dataclass(frozen=True)
class Compiled:
    rules: tuple[WordRule, ...] | None
    reason: str = ""  # why rules is None ("one word", "only function words", ...)


class Language(ABC):
    code: str
    name: str
    or_words: tuple[str, ...] = ()
    # suffixes right after a verb stem that always change its voice (causative, passive,
    # reciprocal); used by Finder(voice="same")
    voice_change: re.Pattern[str] | None = None
    # dictionary placeholders for "someone / something" ('birinin kapısını çalmak'):
    # any word(s) may stand there, so they become slots
    placeholders: tuple[tuple[str, ...], ...] = ()
    token_re: re.Pattern[str] = re.compile(r"\w+")

    @abstractmethod
    def fold(self, text: str) -> Folded:
        """Text for matching: lowercase, canonical letters, Latin script; with offsets."""

    @abstractmethod
    def key(self, expression: str) -> str:
        """Dictionary expression -> lowercase words separated by single spaces."""

    @abstractmethod
    def compile(self, words: list[str], min_letters: int = 0) -> Compiled:
        """WordRules for the words of one expression form (already keyed). Forms whose
        stems have fewer than `min_letters` letters in all are refused (too unspecific)."""

    def skippable(self, word: str) -> bool:
        """A word too small to match on its own (Turkish 'o', 'a'): left out of the pattern,
        its position allows one more word in between instead of refusing the expression."""
        return False

    def fold_word(self, word: str) -> str:
        return self.fold(word).text
