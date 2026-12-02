"""Optional second stage: check candidate hits with Apertium morphology.

    pip install "turkic-mwe[apertium]"          # TurkicNLP + hfst (Linux, macOS)
    from turkic_mwe.verify import ApertiumVerifier
    v = ApertiumVerifier.download(["az"])        # fetches the GPL-3.0 analysers once
    Finder("az", idioms, verifier=v)

For every matched word whose analyses are known, the analyser must agree with the rule:
a verb word needs a verb reading with the expected lemma (*verici* is a noun, not *ver-*;
*qalxmaz* is *qalx-*, not *qal-*), a noun word a lemma compatible with its stem. If an
analysed word disagrees, the hit is rejected (False); if every analysed word agrees, it is
confirmed (True; only the words the analyser knows are checked, so a hit can be confirmed
by one word); if the analyser knows none of the words, there is no verdict (None).

The analysers are Apertium's finite-state transducers, distributed by TurkicNLP
(GPL-3.0-or-later). They are never bundled with this library; their coverage differs by
language (Turkish is large; the Azerbaijani one misses many common forms), which is why an
unknown word gives no verdict instead of a rejection.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .hit import Hit
from .languages.base import WordRule

APERTIUM_CODE = {"tr": "tur", "az": "aze", "uz": "uzb"}
_PLAIN = str.maketrans({"â": "a", "î": "i", "û": "u"})
_APOSTROPHES = str.maketrans({"ʻ": "'", "ʼ": "'", "’": "'", "‘": "'", "`": "'"})
_MODEL_DIR_ENV = "TURKICNLP_MODEL_DIR"


def default_model_dir() -> Path:
    env = os.environ.get(_MODEL_DIR_ENV)
    return Path(env) if env else Path.home() / ".turkicnlp" / "models"


def analyser_path(lang: str, model_dir: Path | None = None) -> Path:
    code = APERTIUM_CODE[lang]
    return (
        (model_dir or default_model_dir()) / code / "Latn/morph/apertium" / f"{code}.automorf.hfst"
    )


def parse(analysis: str) -> tuple[str, frozenset[str]]:
    """'ye<v><tv><past><p3><sg>' -> ('ye', {'v', 'tv', 'past', 'p3', 'sg'});
    compounds ('x<n>+i<cop>') are read from their first part."""
    first = analysis.split("+", 1)[0]
    lemma, _, rest = first.partition("<")
    tags = frozenset(t.strip("<>") for t in ("<" + rest).split("<") if t.strip("<>"))
    # one apostrophe form, as in the rules ('koʻz' -> "ko'z"; Uzbek analysers write ʻ / ʼ)
    return lemma.lower().translate(_APOSTROPHES), tags


def _voice_added(rule: WordRule, lemma: str, tags: frozenset[str]) -> bool:
    """With voice="same": the reading is causative but the dictionary verb is the plain
    lemma ('geçir' = geç<caus> for 'ele geçmek')."""
    if not getattr(rule, "same_voice", False) or "caus" not in tags:
        return False
    plain = lemma.replace("q", "k")
    return any(s.replace("q", "k") == plain for s in rule.verb_stems())


class ApertiumVerifier:
    """Checks hits with Apertium analysers (see module docstring)."""

    def __init__(self, model_dir: str | Path | None = None):
        self.model_dir = Path(model_dir) if model_dir else None
        self._fst: dict[str, Any] = {}
        self._cache: dict[tuple[str, str], tuple[tuple[str, frozenset[str]], ...]] = {}

    @classmethod
    def download(cls, langs: list[str], model_dir: str | Path | None = None) -> ApertiumVerifier:
        """Fetch the analysers through TurkicNLP (once; they are cached on disk)."""
        import turkicnlp

        for lang in langs:
            turkicnlp.download(
                APERTIUM_CODE[lang],
                processors=["morph"],
                model_dir=str(model_dir) if model_dir else None,
            )
        return cls(model_dir)

    def _analyser(self, lang: str) -> Any:
        if lang not in self._fst:
            path = analyser_path(lang, self.model_dir)
            if not path.exists():
                raise FileNotFoundError(
                    f"no Apertium analyser for {lang} at {path}; run "
                    f"ApertiumVerifier.download([{lang!r}]) first"
                )
            try:
                import hfst  # optional dependency
            except ImportError as e:
                raise ImportError('the verifier needs: pip install "turkic-mwe[apertium]"') from e
            self._fst[lang] = hfst.HfstInputStream(str(path)).read()
        return self._fst[lang]

    def analyses(self, lang: str, token: str) -> tuple[tuple[str, frozenset[str]], ...]:
        key = (lang, token)
        if key not in self._cache:
            low = (
                token.replace("I", "ı").replace("İ", "i").lower() if lang != "uz" else token.lower()
            )
            low = low.translate(_PLAIN)  # 'inkâr' -> 'inkar': the analysers know the plain form
            if len(self._cache) >= 200_000:  # per-instance cache, bounded
                self._cache.clear()
            self._cache[key] = tuple(parse(a[0]) for a in self._analyser(lang).lookup(low))
        return self._cache[key]

    def verify(self, lang: str, hit: Hit, words: Sequence[tuple[WordRule, str]]) -> bool | None:
        """`words`: (rule, matched text token) per expression word."""
        if lang not in APERTIUM_CODE:
            return None
        checked = False
        for rule, token in words:
            found = self.analyses(lang, token)
            if not found or rule.kind == "other":
                continue
            checked = True
            if rule.kind == "verb":  # needs a verb reading with the expected lemma
                ok = any(
                    ("v" in tags or "vaux" in tags)
                    and rule.lemma_ok(lemma)
                    and not _voice_added(rule, lemma, tags)
                    for lemma, tags in found
                )
            else:  # a noun position may hold a participle ('açılmayan'): lemma only
                ok = any(rule.lemma_ok(lemma) for lemma, _ in found)
            if not ok:
                return False
        return True if checked else None
