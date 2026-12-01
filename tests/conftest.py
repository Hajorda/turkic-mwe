"""Shared fixtures. The Turkish lexicon here is a tiny list (every headword the test cases
touch), so tests give the same result everywhere; it is test data, not shipped."""

from __future__ import annotations

from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"
TR_LEXICON = FIXTURES / "tr_lexicon_min.txt"


@pytest.fixture(scope="session")
def tr_lexicon() -> Path:
    return TR_LEXICON
