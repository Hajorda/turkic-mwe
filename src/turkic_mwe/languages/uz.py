"""Uzbek (Latin; Cyrillic input is converted to Latin first).

Text: lowercase; every apostrophe form (ʻ ʼ ’ ‘ ' ` ´) becomes "'", so koʻz / ko'z / ko’z /
ko`z are one word (the backtick appears in ~5% of web documents); Cyrillic look-alikes
inside Latin words are fixed; Cyrillic words are transliterated (1995 alphabet:
ш -> sh, ў -> o', 'е' -> 'ye' at the start of a word and after a vowel).

Rules (ported from turkic-idioms sources/uz/corpus.py): verbs (-moq/-mak/-maslik) lose the
infinitive and match by prefix; words of <= 4 letters stay whole and take only noun
endings ('ish' ~ 'ishga', not 'ishlab'); 5-6 letters lose one letter, longer ones two;
a final past-tense verb ('koʻzi tushdi') loses -di/-ti; short stems take short endings.
"""

from __future__ import annotations

import re

from ..fold import Folded, fold
from .base import Compiled, Language, WordRule, index_prefixes

_APOSTROPHES = set("'’‘ʼʻ`´")
_LOOKALIKE = {
    "а": "a",
    "в": "b",
    "е": "e",
    "к": "k",
    "м": "m",
    "н": "h",
    "о": "o",
    "р": "p",
    "с": "c",
    "т": "t",
    "х": "x",
    "у": "y",
    "ь": "",
    "ъ": "'",
}
_CYR2LAT = {
    "а": "a",
    "б": "b",
    "в": "v",
    "г": "g",
    "ғ": "g'",
    "д": "d",
    "ж": "j",
    "з": "z",
    "и": "i",
    "й": "y",
    "к": "k",
    "қ": "q",
    "л": "l",
    "м": "m",
    "н": "n",
    "о": "o",
    "ў": "o'",
    "п": "p",
    "р": "r",
    "с": "s",
    "т": "t",
    "у": "u",
    "ф": "f",
    "х": "x",
    "ҳ": "h",
    "ч": "ch",
    "ш": "sh",
    "щ": "sh",
    "ъ": "'",
    "ь": "",
    "ы": "i",
    "э": "e",
    "ю": "yu",
    "я": "ya",
    "ё": "yo",
    "ц": "s",
}
_VOWELS_CYR = set("аеёиоуўэюя")
_WORD = re.compile(r"\w+")
_CYR = re.compile(r"[Ѐ-ӿ]")


def _mixed_positions(text: str) -> set[int]:
    out: set[int] = set()
    for m in _WORD.finditer(text):
        w = m.group()
        cyr = len(_CYR.findall(w))
        if cyr and sum(c.isascii() and c.isalpha() for c in w) >= cyr:
            out |= {m.start() + i for i, c in enumerate(w) if _CYR.match(c)}
    return out


class _Fold:
    def __init__(self, text: str):
        self.mixed = _mixed_positions(text)

    def __call__(self, cluster: str, text: str, start: int) -> str:
        out = []
        for i, ch in enumerate(cluster):
            pos = start + i
            low = ch.lower()
            if ch in _APOSTROPHES:
                out.append("'")
            elif _CYR.match(low):
                if pos in self.mixed:
                    out.append(_LOOKALIKE.get(low, low))
                elif low == "е":
                    prev = text[pos - 1].lower() if pos else " "
                    out.append(
                        "ye" if not prev.isalpha() or prev in _VOWELS_CYR or prev in "ъь" else "e"
                    )
                else:
                    out.append(_CYR2LAT.get(low, low))
            else:
                out.append(low)
        return "".join(out)


# --- rules ------------------------------------------------------------------------

_MAX_SUFFIX = {2: 3, 3: 4, 4: 5}
_VERB_ENDINGS = ("maslik", "moq", "mak")
FUNCTION_WORDS = frozenset(
    {
        "bilan",
        "bo'l",
        "bir",
        "shu",
        "u",
        "va",
        "ham",
        "uchun",
        "bu",
        "o'z",
        "ol",
        "qil",
        "et",
        "ber",
        "kel",
        "ket",
    }
)
_NOMINAL = re.compile(
    r"(?:(?:i|si|im|ing|imiz|ingiz|lar|lari|larim|laring)?"
    r"(?:ga|ka|qa|da|ta|dan|tan|ni|ning|dagi|day|dek|cha|gacha)?)$"
)


class WholeRule(WordRule):
    """A short word: the word itself + noun endings only."""

    def __init__(self, word: str):
        self.word = word

    @property
    def prefixes(self) -> frozenset[str]:
        return index_prefixes({self.word})

    def matches(self, token: str) -> bool:
        return token.startswith(self.word) and bool(_NOMINAL.match(token[len(self.word) :]))

    def describe(self) -> str:
        return f"word '{self.word}' + noun endings"


class PrefixRule(WordRule):
    def __init__(self, stem: str):
        self.stem = stem

    @property
    def prefixes(self) -> frozenset[str]:
        return index_prefixes({self.stem})

    def matches(self, token: str) -> bool:
        return token.startswith(self.stem) and (
            len(token) - len(self.stem) <= _MAX_SUFFIX.get(len(self.stem), 99)
        )

    def describe(self) -> str:
        return f"stem '{self.stem}' + ending"

    def lemma_ok(self, lemma: str) -> bool:
        return lemma.startswith(self.stem) or self.stem.startswith(lemma)


def word_rules(words: list[str]) -> tuple[list[WordRule], list[str]]:
    rules: list[WordRule] = []
    bare: list[str] = []
    for i, w in enumerate(words):
        end = next((e for e in _VERB_ENDINGS if w.endswith(e) and len(w) - len(e) >= 2), None)
        if end:
            stem = w[: -len(end)]
            rules.append(PrefixRule(stem))
        elif i == len(words) - 1 and i > 0 and w.endswith(("di", "ti")) and len(w) >= 5:
            stem = w[:-2]
            rules.append(PrefixRule(stem))
        elif len(w) <= 4:
            stem = w
            rules.append(WholeRule(w))
        else:
            stem = w[: len(w) - (1 if len(w) <= 6 else 2)]
            rules.append(PrefixRule(stem))
        bare.append(stem)
    return rules, bare


class Uzbek(Language):
    code = "uz"
    name = "Uzbek"
    or_words = ("yoki",)
    placeholders = (
        *((("biror", w)) for w in ("narsa", "narsani", "narsaga", "narsadan")),
        *(
            (w,)
            for w in (
                "birov",
                "birovni",
                "birovga",
                "birovdan",
                "birovning",
                "kimni",
                "kimga",
                "kimdan",
                "kimning",
            )
        ),
    )
    token_re = re.compile(r"[\w']+")

    def fold(self, text: str) -> Folded:
        return fold(text, _Fold(text))

    def key(self, expression: str) -> str:
        s = self.fold(expression).text
        s = re.sub(r"[^\w'…]", " ", s)
        s = re.sub(r"(?<!\w)'|'(?!\w)", " ", s)  # quote marks, not the o'/g' apostrophe
        return " ".join(s.split())

    def compile(self, words: list[str], min_letters: int = 0) -> Compiled:
        if len(words) < 2:
            return Compiled(None, "one word")
        rules, bare = word_rules(words)
        if all(b in FUNCTION_WORDS for b in bare):
            return Compiled(None, "only function words")
        if sum(map(len, bare)) < min_letters:
            return Compiled(None, "too short to be specific")
        return Compiled(tuple(rules))
