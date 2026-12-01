"""A found occurrence of an expression."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class Hit:
    """One occurrence of an expression in a text. All offsets point into the text given
    to `Finder.find` (Python string indexes, end exclusive)."""

    expression: str  # as given to the Finder
    form: str  # the spelling that matched (notation expanded)
    spans: tuple[tuple[int, int], ...]  # one (start, end) per expression word
    matched: str  # the matched words, '…' where words were skipped
    sentence: str  # the sentence containing the hit
    sentence_span: tuple[int, int]
    gap_words: int  # other words between the expression's words
    score: float  # 0-1 ordering score (not a probability)
    why: tuple[tuple[str, str], ...]  # (rule, text token) per word
    verified: bool | None = None  # second-stage check: True / False / not run

    @property
    def start(self) -> int:
        return self.spans[0][0]

    @property
    def end(self) -> int:
        return self.spans[-1][1]

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["spans"] = [list(s) for s in self.spans]
        d["sentence_span"] = list(self.sentence_span)
        d["why"] = [list(w) for w in self.why]
        return d
