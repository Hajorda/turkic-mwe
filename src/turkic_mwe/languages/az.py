"""Azerbaijani (North, Latin script; Soviet-era Cyrillic input is converted).

Text: Turkic casing (I -> ı, İ -> i); schwa stand-ins ǝ/ä -> ə; Romanian ș/ț -> ş/t;
Cyrillic look-alikes inside Latin words ('Divanә', 'һeç'); whole Cyrillic words are
transliterated (1991 alphabet); apostrophes are dropped ('Bakı'da' -> 'bakıda').

Rules (ported from turkic-idioms sources/az/corpus.py, measured ~80-86% precision on
FineWeb-2 hits, METHODS.md §2 there):
- verbs (-maq/-mək) -> stem + any ending up to a length limit ('tap' ~ 'tapdılar'),
  except look-alike words that are not verb forms ('görə', 'qədər', 'böyük');
- other words -> the whole word, or the word without its final vowel (a possessive/case
  ending), then only noun endings ('göz' ~ 'gözünə', not 'gözlədi'; 'qəlbi' ~ 'qəlbində';
  not 'yaralı' ~ 'yaralar'); final q/k may soften (ayaq ~ ayağı, çörək ~ çörəyi);
- a final past-tense verb in a saying ('... getdi') matches by its stem.
"""

from __future__ import annotations

import re

from ..fold import Folded, fold
from .base import Compiled, Language, WordRule, index_prefixes

_LOWER = {"I": "ı", "İ": "i"}
_LETTERS = {"ǝ": "ə", "Ǝ": "ə", "ä": "ə", "Ä": "ə", "ș": "ş", "Ș": "ş", "ț": "t", "Ț": "t"}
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
    "һ": "h",
    "і": "i",
    "ј": "j",
    "ә": "ə",
}
_CYR2LAT = {
    "а": "a",
    "б": "b",
    "в": "v",
    "г": "q",
    "ғ": "ğ",
    "д": "d",
    "е": "e",
    "ә": "ə",
    "ж": "j",
    "з": "z",
    "и": "i",
    "ы": "ı",
    "ј": "y",
    "й": "y",
    "к": "k",
    "ҝ": "g",
    "л": "l",
    "м": "m",
    "н": "n",
    "о": "o",
    "ө": "ö",
    "п": "p",
    "р": "r",
    "с": "s",
    "т": "t",
    "у": "u",
    "ү": "ü",
    "ф": "f",
    "х": "x",
    "һ": "h",
    "ч": "ç",
    "ҹ": "c",
    "ш": "ş",
    "ю": "yu",
    "я": "ya",
    "ё": "yo",
    "ц": "ts",
    "щ": "şç",
    "ъ": "",
    "ь": "",
    "э": "e",
    "і": "i",
}
_WORD = re.compile(r"\w+")
_CYR = re.compile(r"[Ѐ-ӿ]")


def _mixed_positions(text: str) -> set[int]:
    """Indexes of Cyrillic letters inside mostly-Latin words (look-alikes, not script)."""
    out: set[int] = set()
    for m in _WORD.finditer(text):
        w = m.group()
        cyr = len(_CYR.findall(w))
        if cyr and len(w) - cyr >= cyr:
            out |= {m.start() + i for i, c in enumerate(w) if _CYR.match(c)}
    return out


class _Fold:
    def __init__(self, text: str):
        self.mixed = _mixed_positions(text)

    def __call__(self, cluster: str, text: str, start: int) -> str:
        out = []
        for i, ch in enumerate(cluster):
            if ch in _APOSTROPHES:
                continue
            if ch in _LOWER:
                out.append(_LOWER[ch])
                continue
            low = ch.lower()
            if low in _LETTERS:
                out.append(_LETTERS[low])
            elif _CYR.match(low):
                table = _LOOKALIKE if start + i in self.mixed else _CYR2LAT
                out.append(table.get(low, _CYR2LAT.get(low, low)))
            else:
                out.append(low)
        return "".join(out)


# --- rules ------------------------------------------------------------------------

_MAX_SUFFIX = {2: 3, 3: 4, 4: 5}
_MAX_VERB_SUFFIX = {2: 6, 3: 7, 4: 8}  # verb stems ('tap~') take longer endings: tapdılar
_POSS = (
    r"ı|i|u|ü|sı|si|su|sü|ım|im|um|üm|ın|in|un|ün|ımız|imiz|umuz|ümüz|ınız|iniz|unuz|ünüz|"
    r"m|n|mız|miz|muz|müz|nız|niz|nuz|nüz"
)
_CASE = (
    r"a|ə|ya|yə|na|nə|da|də|nda|ndə|dan|dən|ndan|ndən|ı|i|u|ü|nı|ni|nu|nü|yı|yi|yu|yü|"
    r"ın|in|un|ün|nın|nin|nun|nün|dakı|dəki|ndakı|ndəki|la|lə|yla|ylə|ca|cə|tək|"
    r"dır|dir|dur|dür|dı|di|du|dü"
)
_NOMINAL = re.compile(rf"(?:lar|lər)?(?:{_POSS})?(?:{_CASE})?$")
_SOFTEN = {"q": ("ğ",), "k": ("y", "g")}
_UNSOFTEN = {"ğ": "q", "y": "k", "g": "k"}
_VOWELS = set("aıoueəiöü")
_VERB_ENDINGS = ("maq", "mək")
_PAST = ("dı", "di", "du", "dü")
# look like a verb form but are postpositions/adjectives/adverbs
_NOT_VERB_FORMS = frozenset({"görə", "qədər", "sonra", "əvvəl", "böyük"})
# too common to make a pattern specific on their own
FUNCTION_WORDS = frozenset(
    {
        "bir",
        "bu",
        "o",
        "və",
        "ilə",
        "da",
        "də",
        "ki",
        "öz",
        "ol",
        "et",
        "elə",
        "ver",
        "gəl",
        "get",
        "al",
        "qal",
        "sal",
        "çıx",
        "düş",
    }
)


def noun_bases(word: str) -> list[str]:
    """Spellings a noun's endings attach to: the word, the word without its final vowel
    (4+ letters), and q/k softened or restored."""
    out = [word]
    if len(word) >= 4 and word[-1] in _VOWELS:
        out.append(word[:-1])
    for b in list(out):
        out += [b[:-1] + x for x in _SOFTEN.get(b[-1:], ())]
        if b[-1:] in _UNSOFTEN and len(b) >= 4:
            out.append(b[:-1] + _UNSOFTEN[b[-1]])
    return list(dict.fromkeys(out))


# How a verb ending may begin after a short stem (<= SHORT_VERB letters): tense, mood,
# negation, voice, participles, converbs; y- after a vowel-final stem ('ye-yir').
_VERB_START = re.compile(
    r"^(?:$|[ıiuü]r|[aə]r|[ıiuü]b|[aə]c[aə][qk]|[aə]n|[aə]r[aə][qk]|[dt][ıiuü]|m[aə]|"
    r"m[ıiuü]ş|s[aə]|y[ıiuü]r|y[ıiuü]b|y[aə]|[ıiuü]l|[ıiuü]n|d[ıiuü]r|t[ıiuü]r|[ıiuü]ş|"
    r"[ıiuü]m|[ıiuü]z|q|k|t$|"
    r"[aə]$|[aə]l[aə]r|[aə]s[ıi]|[aə]m|s[ıiuü]n|y[aə]l[ıi]|"  # optative, -sın, -ası, -yalı
    # 1pl optative, future (-acağam, -əcəm), -mır, -asan/-müsən
    r"[aə][qk]$|[aə]c[aə]|m[ıiuü]r|[aə]s[aə]n|[aə]s[ıi]n|m[ıiuü]s[aə]n|m[aə]s[aə]n)"
)
# a noun made from the verb ('gəlinlik', 'satıcı'): not a form of the verb
_VERB_DERIVED = re.compile(r"l[ıiuü][qk]|ç[ıiuü]$|ç[ıiuü]l")
SHORT_VERB = 3
# voice / negation suffixes between an analyser's lemma and a dictionary verb stem
_VOICE_NEG = re.compile(r"(?:[ıiuü]?[ln]|[ıiuü]?ş|d[ıiuü]r|t|[ıiuü]r|[aə]r|m[aə])+")


def _kq(s: str) -> str:
    """Compare q/k and ğ/g alike (an analyser may write 'ayak' for 'ayaq')."""
    return s.replace("q", "k").replace("ğ", "g")


class VerbRule(WordRule):
    def __init__(self, stem: str):
        self.stem = stem

    @property
    def prefixes(self) -> frozenset[str]:
        return index_prefixes({self.stem})

    def matches(self, token: str) -> bool:
        if token in _NOT_VERB_FORMS or not token.startswith(self.stem):
            return False
        rest = token[len(self.stem) :]
        if len(rest) > _MAX_VERB_SUFFIX.get(len(self.stem), 99) or _VERB_DERIVED.search(rest):
            return False
        return len(self.stem) > SHORT_VERB or bool(_VERB_START.match(rest))

    def describe(self) -> str:
        return f"verb stem '{self.stem}' + verb ending"

    @property
    def kind(self) -> str:
        return "verb"

    def verb_stems(self) -> frozenset[str]:
        return frozenset({self.stem})

    def lemma_ok(self, lemma: str) -> bool:
        # analysers put voice and negation in tags ('tutul-' = tut<pass>, 'olma-' =
        # ol<neg>): the stem may be the lemma plus such a suffix, never another verb
        stem, lem = _kq(self.stem), _kq(lemma)
        return stem == lem or (
            stem.startswith(lem) and bool(_VOICE_NEG.fullmatch(stem[len(lem) :]))
        )


class NounRule(WordRule):
    def __init__(self, word: str):
        self.word = word
        self.bases = noun_bases(word)

    @property
    def prefixes(self) -> frozenset[str]:
        return index_prefixes(set(self.bases))

    def matches(self, token: str) -> bool:
        return any(
            token.startswith(b) and bool(_NOMINAL.match(token[len(b) :])) for b in self.bases
        )

    def describe(self) -> str:
        return f"noun '{'/'.join(self.bases)}' + noun endings"

    @property
    def kind(self) -> str:
        return "noun"

    def lemma_ok(self, lemma: str) -> bool:
        # dictionary words are often inflected ('başını'): the lemma is a prefix of a base
        lem = _kq(lemma)
        forms = {lem, lem[:-1] + "g", lem[:-1] + "y"} if lem.endswith("k") else {lem}  # ayak~ayağ
        return any(_kq(b).startswith(f) or f.startswith(_kq(b)) for b in self.bases for f in forms)


class StemRule(WordRule):
    """A final past-tense verb in a saying: its stem with a short ending."""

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
        return f"stem '{self.stem}' + short ending"


def word_rules(words: list[str]) -> list[WordRule]:
    rules: list[WordRule] = []
    for i, w in enumerate(words):
        end = next((e for e in _VERB_ENDINGS if w.endswith(e) and len(w) - len(e) >= 2), None)
        if end:
            rules.append(VerbRule(w[: -len(end)]))
        elif i == len(words) - 1 and i > 0 and w.endswith(_PAST) and len(w) >= 5:
            rules.append(StemRule(w[:-2]))
        else:
            rules.append(NounRule(w))
    return rules


class Azerbaijani(Language):
    code = "az"
    name = "Azerbaijani"
    or_words = ("yaxud", "və ya", "ya da")
    voice_change = re.compile(r"^[dt][ıiuü]r")  # causative -dır/-tır (+ -t after a vowel)
    placeholders = (
        *((("bir", w)) for w in ("şey", "şeyi", "şeyə", "şeydən", "şeyin", "şeylə")),
        *(
            (w,)
            for w in (
                "biri",
                "birini",
                "birinə",
                "birindən",
                "birinin",
                "kimisə",
                "kiminsə",
                "kiməsə",
                "kimdənsə",
            )
        ),
    )
    token_re = re.compile(r"\w+")

    def fold(self, text: str) -> Folded:
        return fold(text, _Fold(text))

    def key(self, expression: str) -> str:
        s = self.fold(expression).text
        return " ".join(re.sub(r"[^\w…]", " ", s).split())

    def compile(self, words: list[str], min_letters: int = 0) -> Compiled:
        if len(words) < 2:
            return Compiled(None, "one word")
        rules = word_rules(words)
        bare = [
            r.word if isinstance(r, NounRule) else r.stem  # type: ignore[attr-defined]
            for r in rules
        ]
        if all(b in FUNCTION_WORDS for b in bare):
            return Compiled(None, "only function words")
        if sum(map(len, bare)) < min_letters:
            return Compiled(None, "too short to be specific")
        return Compiled(tuple(rules))
