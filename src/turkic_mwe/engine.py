"""The matcher: idiom words in order, with limited gaps, inside one token list.

Generalised from turkic-idioms' fast Turkish matcher (sources/tr/corpus.py `Matcher`):
- every distinct word rule gets an id; a per-token cache stores which rule ids a token
  matches, so each distinct token is analysed once (web text repeats tokens a lot);
- rules are found for a token through 2-3-letter prefixes;
- patterns are indexed by the ids of their first *two* words, far more selective than the
  first word alone ('bir ...' starts hundreds of idioms);
- order is greedy: each next word is the *first* matching token after the previous one
  within the allowed gap (the reference `match_at` below, kept for tests).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from .languages.base import WordRule

DEFAULT_GAP = 2  # other words allowed between two idiom words (1 for two-word idioms)
SLOT_GAP = 4  # ... where the dictionary writes a slot: 'birinin ... çalmak'
CACHE_MAX = 2_000_000  # cached distinct tokens before the cache is cleared


@dataclass(frozen=True)
class Pattern:
    expression: str  # as the user gave it
    form: str  # the keyed form this pattern was built from
    rules: tuple[WordRule, ...]
    gaps: tuple[int, ...]  # gaps[k]: other words allowed before word k+1


def gaps_for(
    n_words: int,
    slots_before: set[int],
    max_gap: int | None,
    skipped_before: dict[int, int] | None = None,
    two_word_gap: int | None = None,
) -> tuple[int, ...]:
    """Other words allowed before each word after the first: the base gap, a slot's gap where
    the dictionary has '...', plus one per tiny word left out there (Turkish 'o', 'a')."""
    base = (1 if n_words == 2 else DEFAULT_GAP) if max_gap is None else max_gap
    if n_words == 2 and two_word_gap is not None:
        base = two_word_gap
    extra = skipped_before or {}
    return tuple(
        max(base, SLOT_GAP) if k + 1 in slots_before else base + extra.get(k + 1, 0)
        for k in range(n_words - 1)
    )


def match_at(tokens: list[str], start: int, p: Pattern) -> list[int] | None:
    """Reference implementation (slow, obvious): token indexes of a match starting here."""
    if not p.rules[0].matches(tokens[start]):
        return None
    pos, idx = start, [start]
    for k, rule in enumerate(p.rules[1:]):
        for j in range(pos + 1, min(pos + 2 + p.gaps[k], len(tokens))):
            if rule.matches(tokens[j]):
                pos = j
                idx.append(j)
                break
        else:
            return None
    return idx


class Matcher:
    """Indexed, cached matching over many patterns; same results as `match_at`."""

    def __init__(self, patterns: list[Pattern]):
        self.patterns = patterns
        ids: dict[tuple[object, ...], int] = {}
        self.rules: list[WordRule] = []
        self.pw: list[tuple[int, ...]] = []
        for p in patterns:
            row = []
            for r in p.rules:
                sig = r.signature()
                if sig not in ids:
                    ids[sig] = len(self.rules)
                    self.rules.append(r)
                row.append(ids[sig])
            self.pw.append(tuple(row))
        self.prefix: dict[str, list[int]] = defaultdict(list)
        for rid, r in enumerate(self.rules):
            for pre in r.prefixes:
                self.prefix[pre].append(rid)
        self.pair: dict[tuple[int, int], list[int]] = defaultdict(list)
        for pid, ws in enumerate(self.pw):
            self.pair[(ws[0], ws[1])].append(pid)
        self.first_gap = max((p.gaps[0] for p in patterns), default=0)
        self.cache: dict[str, frozenset[int]] = {}

    def rule_ids(self, token: str) -> frozenset[int]:
        r = self.cache.get(token)
        if r is None:
            cands = {
                *self.prefix.get(token[:3], ()),
                *self.prefix.get(token[:2], ()),
                *self.prefix.get(token[:1], ()),
            }
            r = frozenset(w for w in cands if self.rules[w].matches(token))
            if len(self.cache) >= CACHE_MAX:
                self.cache.clear()
            self.cache[token] = r
        return r

    def find(self, tokens: list[str]) -> list[tuple[int, list[int]]]:
        """[(pattern id, token indexes)] for every match in this token list."""
        mw = [self.rule_ids(t) for t in tokens]
        n, out = len(tokens), []
        for i in range(n):
            if not mw[i]:
                continue
            tried: set[int] = set()
            for j in range(i + 1, min(i + 2 + self.first_gap, n)):
                if not mw[j]:
                    continue
                for wa in mw[i]:
                    for wb in mw[j]:
                        for pid in self.pair.get((wa, wb), ()):
                            if pid in tried:
                                continue
                            ws, gaps = self.pw[pid], self.patterns[pid].gaps
                            if j - i - 1 > gaps[0] or any(ws[1] in mw[k] for k in range(i + 1, j)):
                                continue  # too far, or not the first match (greedy order)
                            tried.add(pid)
                            idx, pos = [i, j], j
                            for k, w in enumerate(ws[2:], start=1):
                                for m in range(pos + 1, min(pos + 2 + gaps[k], n)):
                                    if w in mw[m]:
                                        idx.append(m)
                                        pos = m
                                        break
                                else:
                                    break
                            else:
                                out.append((pid, idx))
        return out
