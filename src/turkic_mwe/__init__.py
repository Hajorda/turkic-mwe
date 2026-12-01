"""turkic-mwe: find idioms, proverbs and set phrases in running Turkic text.

from turkic_mwe import Finder
finder = Finder("az", ["göz atmaq"])
finder.find("Səhər qəzetlərə tələsik göz atdı.")
"""

from __future__ import annotations

from ._version import __version__
from .finder import Finder, Verifier
from .hit import Hit
from .languages import SUPPORTED, get_language
from .notation import expand as expand_notation

__all__ = [
    "SUPPORTED",
    "Finder",
    "Hit",
    "Verifier",
    "__version__",
    "expand_notation",
    "get_language",
    "load_expressions",
]


def load_expressions(path: str) -> list[str]:
    """Expressions from a file: .txt (one per line), .jsonl or .csv (an 'expression'
    field/column)."""
    import csv
    import json
    from pathlib import Path

    p = Path(path)
    if p.suffix == ".jsonl":
        with p.open(encoding="utf-8") as f:
            return [json.loads(line)["expression"] for line in f if line.strip()]
    if p.suffix == ".csv":
        with p.open(encoding="utf-8", newline="") as f:
            return [row["expression"] for row in csv.DictReader(f)]
    lines = p.read_text("utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith("#")]
