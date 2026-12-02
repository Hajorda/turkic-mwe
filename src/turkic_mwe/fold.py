"""Text folding that remembers where every character came from.

Matching runs on a *folded* copy of the input (lowercase, canonical letters, Latin
script), but hits must point into the text the user gave. Folding is done per grapheme
cluster (a base character plus combining marks), and every output character records the
start and end of the cluster it came from, so spans map back exactly even when a step
changes the length (Cyrillic 'ш' -> 'sh', a decomposed 'ü' -> one character, an
apostrophe removed).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass

# a base character followed by any combining marks (U+0300-U+036F)
_CLUSTER = re.compile(r".[̀-ͯ]*", re.DOTALL)

# Invisible characters that web text puts *inside* words (soft hyphen, zero-width space and
# joiners, bidi marks, word joiner, BOM): they carry no letter, so folding drops them. The
# word is then one token and spans still cover the original characters.
INVISIBLE = frozenset(
    [
        0xAD,
        0x200B,
        0x200C,
        0x200D,
        0x200E,
        0x200F,
        0x2060,
        0xFEFF,
        0x061C,
        *range(0x202A, 0x202F),
        *range(0x2066, 0x206A),
    ]
)

# (cluster in NFC, original text, cluster start) -> replacement (may be "" or several chars)
CharFold = Callable[[str, str, int], str]


@dataclass(frozen=True)
class Folded:
    """A folded text and, per folded character, the original [start, end) it came from."""

    text: str
    starts: tuple[int, ...]
    ends: tuple[int, ...]

    def span(self, start: int, end: int) -> tuple[int, int]:
        """Original span of the folded span [start, end) (end > start)."""
        return self.starts[start], self.ends[end - 1]


def fold(text: str, char_fold: CharFold) -> Folded:
    out: list[str] = []
    starts: list[int] = []
    ends: list[int] = []
    for m in _CLUSTER.finditer(text):
        cluster = m.group()
        nfc = unicodedata.normalize("NFC", cluster) if len(cluster) > 1 else cluster
        if len(nfc) == 1 and ord(nfc) in INVISIBLE:
            rep = ""
        else:
            if "\uff01" <= nfc[0] <= "\uff5e":  # fullwidth Latin letters and digits
                nfc = unicodedata.normalize("NFKC", nfc)
            rep = char_fold(nfc, text, m.start())
        out.append(rep)
        starts.extend([m.start()] * len(rep))
        ends.extend([m.end()] * len(rep))
    return Folded("".join(out), tuple(starts), tuple(ends))
