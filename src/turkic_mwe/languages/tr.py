"""Turkish.

Text: Turkish casing (I -> ı, İ -> i), circumflex removed (hâlâ ~ hala); tokens are runs of
Turkish letters, so an apostrophe separates a name from its ending ('Ankara'ya').

Rules (ported from turkic-idioms sources/tr/morph.py, which mined 273k FineWeb-2 hits):
- verbs (-mak/-mek): the stem ('atmak' -> 'at'), t->d softening for et/git/güt/tat/dit,
  'de/ye' -> 'di/yi'; stems of <= 4 letters need a whitelisted verb ending ('attı', not
  'ateş'); after the past tense only person/question endings ('altındaki' is not 'aldı');
- nouns: softened stem (kitap ~ kitab), vowel-dropped stem (ağız ~ ağz), endings must be a
  real inflection (not -sız/-lı/-lık: 'gözlük' is not 'göz'), buffer letter after a vowel
  ('hava-sı', not 'havai'), and **case agreement** for oblique cases ('ortada olmak' needs
  'ortada', not 'orta');
- inflected dictionary words ('gözüne', 'ağzını') are split into a root that is in the
  **lexicon** plus an ending, so other persons match ('gözüme', 'ağzımı').

The lexicon is a set of single-word headwords. It is not bundled (the best one, TDK, is
copyrighted): pass `lexicon=` to `Finder`, or set TURKIC_MWE_TR_LEXICON to a file with one
word per line. Without it a suffix heuristic is used and a warning is shown once.
"""

from __future__ import annotations

import os
import re
import warnings
from collections.abc import Iterable
from functools import lru_cache
from pathlib import Path

from ..fold import Folded, fold
from .base import Compiled, Language, WordRule, index_prefixes

ENV_LEXICON = "TURKIC_MWE_TR_LEXICON"
_LOWER = {"I": "ı", "İ": "i", "â": "a", "î": "i", "û": "u", "Â": "a", "Î": "i", "Û": "u"}


def _char_fold(cluster: str, text: str, start: int) -> str:
    # U+0307 (combining dot) is what a naive lowercase of 'İ' leaves behind: drop it
    return "".join(_LOWER.get(ch) or ch.lower() for ch in cluster if ch != "\u0307")


VOWELS = set("aeıioöuü")
_NARROW = set("ıiuü")
_SOFTEN = {"p": "b", "ç": "c", "t": "d", "k": "ğ"}

_VERB_END = re.compile(
    r"^(?:"
    r"[ıiuü]?yor|[ae]cak|[ae]cek|[ae]c[ae]ğ|[ae]r|[ıiuü]r|m[ae]z|m[ae]|m[ıiuü]ş|"
    r"[dt][ıiuü]|[dt][ıiuü]ğ|[ae]bil|[ae]m[ae]|s[ae]|[ae]l[ıi]m|[ıiuü]n|[ıiuü]l|t[ıiuü]r|"
    r"d[ıiuü]r|[ıiuü]p|[ae]r[ae]k|[ıiuü]nc[ae]|m[ae]d[ae]n|m[ae]k|m[ae]s[ıi]|m[ae]y|"
    r"[ae]n|y[ae]n|y[ae]|y[ıiuü]p|y[ae]r[ae]k|y[ıiuü]nc[ae]|y[ae]c[ae]|y[ae]bil|"
    r"m[ae]l[ıi]|m[ae]kt[ae]|[ae]yım|[ae]sı|t|r|n|l|"
    r"m[ıiuü]yor|s[ıiuü]n|[ae]m[ıiuü]yor|y[ae]m[ıiuü]yor|y[ae]m[ae]"  # vermiyor, versin, alamıyor
    r")"
)
# what may follow a verb ending: person, plural, question, relative/participle and case endings
_VERB_TAIL = (
    r"(?:l[ae]r|[ıiuü]?[mnzk]|[ıiuü]?n[ıiuü]z|[ıiuü]?m[ıiuü]z|s[ıiuü]n|d[ıiuü]r|t[ıiuü]r|"
    r"[ıiuü]|[ae]|[dt][ae]n?|l[ae]|y[ae]|[ıiuü]n|n[ıiuü]n|k[ıi]|s[ıi]|y[ıiuü]|m[ıiuü]|y[ıiuü]z|"
    r"ys[ae]|s[ae]|[dt][ıiuü]|m[ıiuü]ş|ğ[ıiuü]?|c[ae]ğ?|[ıiuü]ml[ae]r|[ıiuü]r|[ae]r|m[ae]z|m[ae]|"
    r"[ae]bil|[ıiuü]yor|k[ae]n|l[ıi]|m[ae]k|y[ae]c[ae]ğ?|[ae]c[ae]ğ?|y[ıiuü]p|[ıiuü]p|d[ae]){0,6}$"
)
_VERB_FULL = re.compile(_VERB_END.pattern + _VERB_TAIL)
_NOUN_END = re.compile(
    r"^(?:l[ae]r)?"
    r"(?:[ıiuü]m|[ıiuü]n|[ıiuü]|s[ıiuü]|[ıiuü]m[ıiuü]z|[ıiuü]n[ıiuü]z|l[ae]r[ıi]|m|n|"
    r"m[ıiuü]z|n[ıiuü]z)?"
    r"(?:n|y)?"
    r"(?:[ae]|[ıiuü]|d[ae]|t[ae]|d[ae]n|t[ae]n|l[ae]|y[ae]|yl[ae]|[ıiuü]n|n[ıiuü]n|"
    r"k[ıi]|d[ae]k[ıi]|ç[ae]|c[ae]|d[ıiuü]r|t[ıiuü]r)?$"
)
_STRIP = re.compile(
    r"(?:l[ae]r)?(?:[ıiuü]m[ıiuü]z|[ıiuü]n[ıiuü]z|s[ıiuü]|[ıiuü]n|[ıiuü]m|[ıiuü])?"
    r"(?:n)?(?:[ae]|[ıiuü]|d[ae]|t[ae]|d[ae]n|t[ae]n|y[ae]|yl[ae]|l[ae]|[ıiuü]n)$"
)
_IRREGULAR_VERBS = {
    "de": ["de", "di"],
    "ye": ["ye", "yi"],
    "et": ["et", "ed"],
    "git": ["git", "gid"],
    "güt": ["güt", "güd"],
    "tat": ["tat", "tad"],
    "dit": ["dit", "did"],
}
SHORT = 4
# voice / negation / ability suffixes between an analyser's lemma and a dictionary stem
_VOICE_NEG = re.compile(
    r"(?:[ıiuü]?[ln]|[ıiuü]?ş|d[ıiuü]r|t[ıiuü]r|t|[ıiuü]r|[ae]r|m[ae]|[ae]m[ae]|y[ae]m[ae])+"
)
STRUCTURAL = {"nom", "i", "acc"}
_PAST = re.compile(r"^[dt][ıiuü](?!r)")
_YOR = re.compile(r"^[ıiuü]yor")
_AFTER_PAST = re.compile(
    r"^(?:|m|n|k.*|n[ıiuü]z|m[ıiuü]z|l[ae]r|ğ.*|r|r[ıiuü]|ys[ae].*|s[ae].*|"
    r"m[ıiuü].*|y[ıiuü]z|n[ıiuü]z.*|l[ae]r.*)$"  # k.*: participle -dık (verdikleri, aldıktan)
)
_DERIVATION = re.compile(
    r"^(?:l[ae]n|l[ae]ş|l[ıiuü]k|l[ae]t|[cç][ıiuü]|s[ae]l|s[ae]|"
    r"ms[ıi]|[ıiuü]ms[ıi]|c[ae]ğ[ıi]z|c[ıi]k|ç[ıi]k|[ıiuü]mtırak)"
)
_CONS_OK_VERB = re.compile(r"^(?:[dt][ıiuü]|m[ae]|m[ıiuü]ş|m[ıiuü]yor|s[ae]|s[ıiuü]n|t[ıiuü]r)")
_CONS_OK_NOUN = re.compile(
    r"^(?:[dt][ae]|l[ae]r|l[ıiuü]|l[ae]$|s[ıiuü]z|ç[ae]|c[ae]|"
    r"[dt][ıiuü]r)"
)


def _noun_stems(word: str) -> set[str]:
    stems = {word}
    if word[-1] in _SOFTEN and len(word) >= 3:
        stems.add(word[:-1] + _SOFTEN[word[-1]])
    if (
        4 <= len(word) <= 6
        and word[-1] not in VOWELS
        and word[-2] in _NARROW
        and sum(c in VOWELS for c in word) == 2
    ):
        stems.add(word[:-2] + word[-1])
    return stems


def case_class(rest: str) -> str:
    """Grammatical case of a noun ending (what follows the root)."""
    r = re.sub(r"^l[ae]r", "", rest)
    if not r:
        return "nom"
    if re.search(r"[dt][ae]n$", r):
        return "abl"
    if re.search(r"[dt][ae](k[ıi])?$", r):
        return "loc"
    if re.search(r"(^|y|[ıiuü]n?)l[ae]$", r):
        return "ins"
    if len(r) >= 3 and re.search(r"n[ıiuü]n$|[ıiuü]n[ıiuü]n$", r):
        return "gen"
    if re.search(r"n[ıiuü]$", r):
        return "acc"
    if re.search(r"[ae]$", r):
        return "dat"
    if re.search(r"[ıiuü]$", r):
        return "i"
    return "nom"


def compatible(a: str, b: str) -> bool:
    return a == b or (a in STRUCTURAL and b in STRUCTURAL)


def _root_forms(root: str) -> list[str]:
    forms = [root]
    unsoft = {"b": "p", "c": "ç", "d": "t", "ğ": "k"}
    if root and root[-1] in unsoft:
        forms.append(root[:-1] + unsoft[root[-1]])
    if len(root) >= 3 and root[-1] not in VOWELS and root[-2] not in VOWELS:
        forms += [root[:-1] + v + root[-1] for v in "ıiuü"]
    return forms


def split_root(word: str, lexicon: frozenset[str]) -> tuple[str, str, str] | None:
    """'alaya' -> ('alay', 'a', 'alay'); 'ağzını' -> ('ağz', 'ını', 'ağız')."""
    for k in range(len(word) - 1, 1, -1):
        root, suf = word[:k], word[k:]
        if not _NOUN_END.match(suf):
            continue
        for base in _root_forms(root):
            if base in lexicon:
                return root, suf, base
    return None


class TurkishRule(WordRule):
    def __init__(
        self, stems: frozenset[str], kind: str, case: str, yor_stems: frozenset[str] = frozenset()
    ):
        self.stems, self._kind, self.case = stems, kind, case
        # a verb's final a/e drops before -(I)yor: oyna- -> oynuyor, anla- -> anlıyor
        self.yor_stems = yor_stems

    @property
    def kind(self) -> str:
        return self._kind

    def verb_stems(self) -> frozenset[str]:
        return self.stems | self.yor_stems if self._kind == "verb" else frozenset()

    @property
    def prefixes(self) -> frozenset[str]:
        return index_prefixes(self.stems | self.yor_stems)

    def describe(self) -> str:
        case = f", case {self.case}" if self._kind == "noun" and self.case != "nom" else ""
        yor = f" (+{'/'.join(sorted(self.yor_stems))}-Iyor)" if self.yor_stems else ""
        return f"{self.kind} '{'/'.join(sorted(self.stems))}'{yor}{case}"

    def lemma_ok(self, lemma: str) -> bool:
        if self._kind == "verb":
            # analysers keep voice/negation/ability in tags: 'getireme-' = getir<abil><neg>
            return any(
                s == lemma or (s.startswith(lemma) and bool(_VOICE_NEG.fullmatch(s[len(lemma) :])))
                for s in self.stems
            )
        return any(s.startswith(lemma) or lemma.startswith(s) for s in self.stems)

    def matches(self, token: str) -> bool:
        if any(token.startswith(y) and _YOR.match(token[len(y) :]) for y in self.yor_stems):
            return True
        for s in self.stems:
            if not token.startswith(s):
                continue
            rest = token[len(s) :]
            if self._kind == "noun":
                if rest and s[-1] in VOWELS and rest[0] in VOWELS:
                    continue
                if rest and (_DERIVATION.match(rest) or not _NOUN_END.match(rest)):
                    continue
                if self.case != "any" and not compatible(case_class(rest), self.case):
                    continue
                if not rest:
                    return True
            elif not rest:
                return True
            cons_ok = _CONS_OK_VERB if self._kind == "verb" else _CONS_OK_NOUN
            if s[-1] not in VOWELS and rest[0] not in VOWELS and not cons_ok.match(rest):
                continue
            if self._kind == "verb" and _VERB_FULL.match(rest):
                m = _PAST.match(rest)
                if m and not _AFTER_PAST.match(rest[m.end() :]):
                    continue
                return True
            if self._kind == "noun" and _NOUN_END.match(rest):
                return True
        return False


def word_rule(word: str, is_last: bool, lexicon: frozenset[str]) -> TurkishRule | None:
    w = word
    if is_last and w.endswith(("mak", "mek")) and len(w) > 4:
        stem = w[:-3]
        vstems = frozenset(_IRREGULAR_VERBS.get(stem, [stem]))
        yor = (
            frozenset({stem[:-1]})
            if len(stem) >= 3 and stem[-1] in "ae" and stem not in _IRREGULAR_VERBS
            else frozenset()
        )
        return TurkishRule(vstems, "verb", "any", yor)
    if w in lexicon or not lexicon:
        stems, case = _noun_stems(w), "nom"
        if not lexicon:
            m = _STRIP.search(w)
            if m and m.start() >= 3:
                stems |= _noun_stems(w[: m.start()])
                case = case_class(w[m.start() :])
    elif sp := split_root(w, lexicon):
        root, suf, base = sp
        stems, case = _noun_stems(base) | {root}, case_class(suf)
    else:
        stems, case = _noun_stems(w), "nom"
    stems = {s for s in stems if len(s) >= 2}
    return TurkishRule(frozenset(stems), "noun", case) if stems else None


@lru_cache(maxsize=8)
def _read_lexicon(path: str) -> frozenset[str]:
    return frozenset(Path(path).read_text("utf-8").split())


def load_lexicon(lexicon: str | Path | Iterable[str] | None) -> frozenset[str]:
    """A headword set from a file path, an iterable, or the environment variable."""
    if lexicon is None:
        env = os.environ.get(ENV_LEXICON)
        if not env:
            warnings.warn(
                "Turkish: no lexicon given, so inflected dictionary words ('gözüne') are "
                f"split by a suffix heuristic; pass lexicon= or set {ENV_LEXICON}",
                stacklevel=3,
            )
            return frozenset()
        lexicon = env
    if isinstance(lexicon, (str, Path)):
        return _read_lexicon(str(lexicon))
    return frozenset(
        w.strip().replace("I", "ı").replace("İ", "i").lower() for w in lexicon if w.strip()
    )


class Turkish(Language):
    code = "tr"
    name = "Turkish"
    or_words = ("veya", "ya da")
    voice_change = re.compile(r"^[dt][ıiuü]r")  # causative -DIr/-tIr (+ -t after a vowel)
    placeholders = (
        *((("bir", w)) for w in ("şey", "şeyi", "şeye", "şeyden", "şeyin", "şeyle")),
        *(
            (w,)
            for w in (
                "biri",
                "birini",
                "birine",
                "birinden",
                "birinin",
                "biriyle",
                "birisi",
                "birisini",
                "birisine",
                "birisinden",
                "birisinin",
            )
        ),
    )
    token_re = re.compile(r"[a-zçğıöşü]+")

    def __init__(self, lexicon: str | Path | Iterable[str] | None = None):
        self.lexicon = load_lexicon(lexicon)

    def fold(self, text: str) -> Folded:
        return fold(text, _char_fold)

    def key(self, expression: str) -> str:
        s = self.fold(expression).text
        s = re.sub(r"['’‘ʼʻ`´]", " ", s)  # text splits at an apostrophe too ('Allah'a')
        return " ".join(re.sub(r"[^\w…]", " ", s).split())

    def skippable(self, word: str) -> bool:
        return len(word) < 2

    def compile(self, words: list[str], min_letters: int = 0) -> Compiled:
        if len(words) < 2:
            return Compiled(None, "one word")
        rules = [word_rule(w, i == len(words) - 1, self.lexicon) for i, w in enumerate(words)]
        if any(r is None for r in rules):
            return Compiled(None, "a word too short to match")
        # letters of the stems, as in az and uz (the infinitive ending is not counted)
        last = words[-1]
        letters = sum(len(w) for w in words) - (3 if last.endswith(("mak", "mek")) else 0)
        if letters < min_letters:
            return Compiled(None, "too short to be specific")
        return Compiled(tuple(r for r in rules if r is not None))
