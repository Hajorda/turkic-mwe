"""The public entry point: `Finder(lang, expressions).find(text)`."""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Iterable, Iterator, Sequence
from pathlib import Path
from typing import Protocol

from .engine import Matcher, Pattern, gaps_for
from .fold import Folded
from .hit import Hit
from .languages import get_language
from .languages.base import SameVoice, WordRule
from .notation import SLOT, expand

# sentence boundary: . ! ? … followed by whitespace, or a line break
_SENT_END = re.compile(r"(?<=[.!?…])\s+|\n+")
GAP_PENALTY = 0.15


class Verifier(Protocol):
    """Second-stage check of a candidate hit (see turkic_mwe.verify)."""

    def verify(self, lang: str, hit: Hit, words: Sequence[tuple[WordRule, str]]) -> bool | None: ...


class Finder:
    """Finds known expressions in text, in any inflected form.

    >>> f = Finder("az", ["göz atmaq"])
    >>> [h.matched for h in f.find("Səhər qəzetlərə tələsik göz atdı.")]
    ['göz atdı']
    """

    def __init__(
        self,
        lang: str,
        expressions: Iterable[str],
        *,
        lexicon: str | Path | Iterable[str] | None = None,
        max_gap: int | None = None,
        min_letters: int = 5,
        voice: str = "same",
        verifier: Verifier | None = None,
    ):
        """
        lang         "tr", "az" or "uz"
        expressions  dictionary forms; notation is expanded ('a (veya b) etmek',
                     'ol(ma)maq', 'birinin ... çalmak')
        lexicon      Turkish only: headword file or iterable (see languages.tr)
        max_gap      other words allowed between expression words (default 1 for two-word
                     expressions, else 2; a '...' slot allows 4)
        min_letters  refuse expressions whose stems have fewer letters in all (they match
                     too much text); 5 keeps 'göz atmaq'. turkic-idioms mined with 7.
        voice        "same" (default): causative forms are refused ('atmak' does not match
                     'attırdı', 'başı qarışmaq' not 'başını qarışdırmaq'): a causative is
                     usually another idiom. Unambiguous suffixes here; the verifier also uses
                     the analyser's caus tag. "any": causatives allowed too (+0.7 points of
                     PARSEME recall, -1.3 to -1.7 points of precision). Passives always match.
        verifier     optional second stage, e.g. turkic_mwe.verify.ApertiumVerifier()
        """
        if max_gap is not None and max_gap < 0:
            raise ValueError("max_gap must be >= 0")
        if voice not in ("any", "same"):
            raise ValueError('voice must be "any" or "same"')
        self.lang = lang
        self.language = get_language(lang, lexicon=lexicon)
        self.verifier = verifier
        self.skipped: dict[str, str] = {}
        patterns: list[Pattern] = []
        seen: set[tuple[object, ...]] = set()
        for expression in dict.fromkeys(e.strip() for e in expressions if e and e.strip()):
            reasons, n_before = [], len(patterns)
            forms = expand(expression, self.language.or_words) or {expression}
            for form in sorted(forms):
                words: list[str] = []
                slots: set[int] = set()
                skipped_before: dict[int, int] = {}
                for w in self._with_placeholders(self.language.key(form).split()):
                    if w == SLOT:
                        slots.add(len(words))
                    elif self.language.skippable(w) and words:
                        skipped_before[len(words)] = skipped_before.get(len(words), 0) + 1
                    elif not self.language.skippable(w):
                        words.append(w)
                if skipped_before and len(words) < 3:
                    # 'bir o kadar' -> 'bir … kadar' would match almost anything
                    reasons.append("a tiny word left out leaves too little")
                    continue
                compiled = self.language.compile(words, min_letters)
                if compiled.rules is None:
                    reasons.append(compiled.reason)
                    continue
                rules = compiled.rules
                change = self.language.voice_change
                if voice == "same" and change is not None:
                    rules = tuple(SameVoice(r, change) if r.kind == "verb" else r for r in rules)
                gaps = gaps_for(len(words), slots, max_gap, skipped_before)
                sig = (expression, tuple(words), gaps)
                if sig not in seen:
                    seen.add(sig)
                    patterns.append(Pattern(expression, " ".join(words), rules, gaps))
            if len(patterns) == n_before:
                self.skipped[expression] = reasons[0] if reasons else "no usable form"
        self.patterns = patterns
        self._matcher = Matcher(patterns)

    def _with_placeholders(self, words: list[str]) -> list[str]:
        """'birinin kapısını çalmak' -> ['kapısını', 'çalmak']: a *leading* placeholder
        ("someone's") is dropped, the matcher needs no word there. Placeholders inside an
        expression stay literal: dropping them leaves too little ('dünya birinin olmak'
        -> 'dünya … olmak' matched 'Dünya Şampiyonu olduğuna'; parity check, 2026-12-01)."""
        phrases = sorted(self.language.placeholders, key=len, reverse=True)
        i = 0
        while True:
            ph = next((p for p in phrases if tuple(words[i : i + len(p)]) == p), None)
            if not ph or len(words) - i - len(ph) < 2:
                return words[i:]
            i += len(ph)

    def __repr__(self) -> str:
        return (
            f"Finder({self.lang!r}, {len({p.expression for p in self.patterns})} "
            f"expressions, {len(self.patterns)} patterns)"
        )

    # --- finding -------------------------------------------------------------------

    def find(self, text: str) -> list[Hit]:
        """Every occurrence in `text`, ordered by position. Matches never cross a
        sentence boundary."""
        folded = self.language.fold(text)
        ft = folded.text
        best: dict[tuple[str, tuple[tuple[int, int], ...]], tuple[int, Hit]] = {}
        start = 0
        for m in [*_SENT_END.finditer(ft), None]:
            end = m.start() if m else len(ft)
            if end > start:
                for literal, hit in self._find_in(text, folded, start, end):
                    k = (hit.expression, hit.spans)
                    # two spellings of one expression on the same words ('ol(ma)maq'):
                    # keep the one whose dictionary words appear most literally
                    if k not in best or literal > best[k][0]:
                        best[k] = (literal, hit)
            start = m.end() if m else end
        return sorted((h for _, h in best.values()), key=lambda h: (h.start, h.end, h.expression))

    def find_iter(self, texts: Iterable[str]) -> Iterator[tuple[int, Hit]]:
        """(text number, hit) for a stream of texts; nothing is kept between texts."""
        for i, text in enumerate(texts):
            for hit in self.find(text):
                yield i, hit

    def _find_in(self, text: str, folded: Folded, a: int, b: int) -> list[tuple[int, Hit]]:
        toks = list(self.language.token_re.finditer(folded.text, a, b))
        if len(toks) < 2:
            return []
        s0, s1 = folded.span(a, b)
        sentence = text[s0:s1].strip()
        s0 += len(text[s0:s1]) - len(text[s0:s1].lstrip())
        s1 = s0 + len(sentence)
        out = []
        for pid, idx in self._matcher.find([t.group() for t in toks]):
            p = self.patterns[pid]
            spans = tuple(folded.span(toks[k].start(), toks[k].end()) for k in idx)
            gap = sum(idx[k + 1] - idx[k] - 1 for k in range(len(idx) - 1))
            parts = []
            for k, (x, y) in enumerate(spans):
                if k and idx[k] - idx[k - 1] > 1:
                    parts.append("…")
                parts.append(text[x:y])
            hit = Hit(
                expression=p.expression,
                form=p.form,
                spans=spans,
                matched=" ".join(parts),
                sentence=sentence,
                sentence_span=(s0, s1),
                gap_words=gap,
                score=round(max(0.1, 1.0 - GAP_PENALTY * gap), 3),
                why=tuple(
                    (r.describe(), text[x:y]) for r, (x, y) in zip(p.rules, spans, strict=True)
                ),
            )
            literal = sum(
                toks[k].group().startswith(w) or w.startswith(toks[k].group())
                for k, w in zip(idx, p.form.split(), strict=True)
            )
            words = [(r, text[x:y]) for r, (x, y) in zip(p.rules, spans, strict=True)]
            out.append((literal, self._verify(hit, words)))
        return out

    def _verify(self, hit: Hit, words: list[tuple[WordRule, str]]) -> Hit:
        if self.verifier is None:
            return hit
        ok = self.verifier.verify(self.lang, hit, words)
        if ok is None:
            return hit
        score = max(hit.score, 0.9) if ok else round(hit.score * 0.2, 3)
        return dataclasses.replace(hit, verified=ok, score=score)

    # --- inspection -----------------------------------------------------------------

    def explain(self, expression: str, token: str) -> str:
        """Why `token` is or is not accepted as a form of each word of `expression`."""
        fold_token = self.language.fold(token).text
        lines = []
        for p in self.patterns:
            if p.expression != expression:
                continue
            lines.append(f"form '{p.form}':")
            for word, rule in zip(p.form.split(), p.rules, strict=True):
                ok = "yes" if rule.matches(fold_token) else "no "
                lines.append(f"  {ok}  {word:<16} {rule.describe()}")
        if not lines:
            why = self.skipped.get(expression, "not given to this Finder")
            return f"'{expression}': no pattern ({why})"
        return "\n".join(lines)
