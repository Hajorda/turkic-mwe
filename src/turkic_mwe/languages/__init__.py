"""Language packs. `get_language("az")` returns a ready pack; see base.Language."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from .base import Compiled, Language, WordRule

SUPPORTED = ("tr", "az", "uz")
NAMES = {"tr": "Turkish", "az": "Azerbaijani", "uz": "Uzbek"}


def get_language(code: str, *, lexicon: str | Path | Iterable[str] | None = None) -> Language:
    """The pack for an ISO 639-1 code. `lexicon` is used by Turkish only."""
    if code == "tr":
        from .tr import Turkish

        return Turkish(lexicon)
    if code == "az":
        from .az import Azerbaijani

        return Azerbaijani()
    if code == "uz":
        from .uz import Uzbek

        return Uzbek()
    raise ValueError(f"unsupported language {code!r}; supported: {', '.join(SUPPORTED)}")


__all__ = ["NAMES", "SUPPORTED", "Compiled", "Language", "WordRule", "get_language"]
