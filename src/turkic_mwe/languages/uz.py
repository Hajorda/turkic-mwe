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


# endings after a noun: plural, possessive, case (-ga after most letters, -ka after k, -qa
# after q), copula and adverb endings
_NOUN_TAIL = re.compile(
    r"^(?:lar)?(?:im|ing|imiz|ingiz|i|si|lari)?(?:lar)?"
    r"(?:ga|ka|qa|da|dan|ni|ning|niki|dagi|day|dek|cha|gacha|dir|mi|ku|gina)?$"
)
# endings that may already be on the dictionary word ('ko'zi', 'yuragini'): the bare stem is
# tried too, so 'ko'zim', 'ko'zlari' match
_STRIP = ("ining", "ini", "ning", "ni", "si", "i", "ga", "ka", "qa", "da", "dan", "lari", "lar")


def _noun_tail_ok(last: str, tail: str) -> bool:
    """A noun ending, with the right dative letter for the letter it follows."""
    if not _NOUN_TAIL.match(tail):
        return False
    if tail.endswith(("ka", "qa", "ga")):
        prev = (tail[:-2] or last)[-1]
        return prev == tail[-2] if prev in "kq" else tail.endswith("ga")
    return True


def _noun_stems(word: str) -> set[str]:
    """Stems a noun may show: yurak -> yurag(i), ko'ngil -> ko'ngl(i), oq -> og'(i), and the
    word without an ending it already carries (ko'zi -> ko'z)."""
    bases, todo = {word}, [word]
    while todo:  # 'og'ziga' -> 'og'zi' -> 'og'z'
        w = todo.pop()
        for suf in _STRIP:
            if w.endswith(suf) and len(w) - len(suf) >= 3 and w[: -len(suf)] not in bases:
                bases.add(w[: -len(suf)])
                todo.append(w[: -len(suf)])
    out = set(bases)
    for w in bases:
        if w[-1:] == "k":
            out.add(w[:-1] + "g")
        if w[-1:] == "q":
            out.add(w[:-1] + "g'")
        if len(w) >= 5 and w[-2] in "iu" and w[-1] not in "aeiou'":
            out.add(w[:-2] + w[-1])
    return out


class NounRule(WordRule):
    """A noun: the word (or its softened/contracted stem) + noun endings, nothing else."""

    def __init__(self, word: str):
        self.word = word
        self.stems = _noun_stems(word)

    @property
    def prefixes(self) -> frozenset[str]:
        return index_prefixes(self.stems)

    def matches(self, token: str) -> bool:
        return any(
            token.startswith(s) and _noun_tail_ok(s[-1:], token[len(s) :]) for s in self.stems
        )

    def describe(self) -> str:
        return f"noun '{self.word}' + noun endings"

    def lemma_ok(self, lemma: str) -> bool:
        return lemma.startswith(self.word) or self.word.startswith(lemma)


WholeRule = NounRule  # kept for old imports


class PrefixRule(WordRule):
    """A verb stem followed by an ending."""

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


# How a verb ending may begin after a short stem (<= SHORT_VERB letters): past -di/-ti
# (-dim, -ding, -dik, -dilar), participles -gan/-kan/-qan, converbs -ib/-b, -gach,
# -guncha, present -a/-y + person (-adi, -aman, -ayotgan, -adigan), conditional -sa,
# negation -ma/-mas/-mang, verbal noun -ish, imperative -sin/-ing/-gin, voice -il/-in/-dir
# /-tir/-kaz/-giz, future -moqchi, -moqda. Not: 'boshqa' (bos-), 'bilan' (bil-), 'oldin'
# (ol-), adjectives/nouns made from verbs ('ochiq', 'soliq', 'o'quvchi').
_VERB_START = re.compile(
    r"^(?:$|[dt]i(?:$|m|ng|k|lar|r)|[gkq][ao]n|[gkq]ach|[gkq]uncha|[gkq]ani|[gkq]in|[gkq]il|"
    r"yap|moq|[ay]di(?:$|gan|lar|m|ng|k|r)|a$|a[dmsy]|y$|y[ad]|ib|b$|sa|ma|mang|ar|r$|ish|sin|ing|il|in|dir|tir|"
    r"kaz|giz|gaz|t$|ayotgan|yotgan|sh(?:$|[ia]|d|g|l|m|n))"  # -sh after a vowel: 'ula-sh'
)
_VERB_DERIVED = re.compile(r"^(?:iq|uq|uv(?:chi)?|chi|lik|qa$|inchak|[gkq]azma|[gkq]ich)")
SHORT_VERB = 3
_MAX_VERB_SUFFIX = {2: 7, 3: 8, 4: 9}


class VerbRule(PrefixRule):
    """A verb stem: short stems need a real verb ending (see _VERB_START)."""

    def matches(self, token: str) -> bool:
        if not token.startswith(self.stem):
            return False
        rest = token[len(self.stem) :]
        if len(rest) > _MAX_VERB_SUFFIX.get(len(self.stem), 99) or _VERB_DERIVED.match(rest):
            return False
        return len(self.stem) > SHORT_VERB or bool(_VERB_START.match(rest))

    def describe(self) -> str:
        return f"verb stem '{self.stem}' + verb ending"

    @property
    def kind(self) -> str:
        return "verb"

    def verb_stems(self) -> frozenset[str]:
        return frozenset({self.stem})


def word_rules(words: list[str]) -> tuple[list[WordRule], list[str]]:
    rules: list[WordRule] = []
    bare: list[str] = []
    for i, w in enumerate(words):
        end = next((e for e in _VERB_ENDINGS if w.endswith(e) and len(w) - len(e) >= 2), None)
        if end:
            stem = w[: -len(end)]
            rules.append(VerbRule(stem))
        elif i == len(words) - 1 and i > 0 and w.endswith(("di", "ti")) and len(w) >= 5:
            stem = w[:-2]
            rules.append(VerbRule(stem))
        elif i == len(words) - 1 and i > 0 and w.endswith(("ar", "ir", "ur")) and len(w) >= 5:
            stem = w[:-2]  # aorist 'kesar' ~ 'kesadi', 'kesmoqda'
            rules.append(VerbRule(stem))
        else:
            stem = w
            rules.append(NounRule(w))
        bare.append(stem)
    return rules, bare


class Uzbek(Language):
    code = "uz"
    name = "Uzbek"
    or_words = ("yoki",)
    voice_change = re.compile(r"^(?:[dt]ir|[gk]iz|[gkq]az)")  # causatives (+ -t after a vowel)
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
    token_re = re.compile(r"\w(?:[\w']*\w)?")  # an apostrophe only inside a word, not a quote mark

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
