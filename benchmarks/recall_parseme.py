"""Recall on PARSEME 1.2 Turkish: are hand-annotated verbal idioms found?

    .venv/bin/python benchmarks/recall_parseme.py

Gold: every PARSEME-TR verbal-idiom (VID) occurrence that turkic-idioms merged with a
dictionary entry (TDK, Wiktionary, ...). The library gets the *dictionary* forms of that
entry (expression + variants), as a user would, and must find the annotated words in the
sentence. A hit counts when its spans cover all annotated tokens (strict) or at least the
annotated verb (lenient). Misses are grouped by cause. PARSEME is CC BY-NC-SA 4.0: used
here only to measure, never shipped. Output: benchmarks/out/recall_parseme.json.
"""

from __future__ import annotations

import json
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
IDIOMS = HERE.parent.parent / "turkic-idioms"

from turkic_mwe import Finder  # noqa: E402

LEXICON: Path | list[str] = IDIOMS / "data/raw/tr/kaggle_tdk/headwords.txt"
if "--no-lexicon" in sys.argv:  # measure the suffix heuristic used without a word list
    sys.argv.remove("--no-lexicon")
    LEXICON = []
VOICE = sys.argv[1] if len(sys.argv) > 1 else "same"
DICTIONARY = {"tdk", "tdk_ads", "trwiktionary", "coltekin", "turkcedersi", "meb_ogm", "kaikki"}


def main() -> None:
    rows = [json.loads(x) for x in (IDIOMS / "data/processed/tr/idioms.jsonl").open()]
    gold = []
    for r in rows:
        if "parseme" not in r["sources"] or not DICTIONARY & set(r["sources"]):
            continue
        forms = [r["expression"], *r["variants"]]
        gold.extend(
            (r["key"], forms, e["text"], [tuple(s) for s in e["spans"]])
            for e in r["examples"]
            if e.get("source") == "parseme" and e.get("spans")
        )
    print(f"{len(gold):,} annotated occurrences of {len({g[0] for g in gold}):,} dictionary idioms")

    finders: dict[str, Finder] = {}
    strict = lenient = 0
    causes: Counter[str] = Counter()
    misses = []
    for key, forms, text, spans in gold:
        if key not in finders:
            finders[key] = Finder("tr", forms, lexicon=LEXICON, min_letters=0, voice=VOICE)
        f = finders[key]
        hits = f.find(text)
        covered = [set(h.spans) for h in hits]
        if any(set(spans) <= c for c in covered):
            strict += 1
            lenient += 1
            continue
        if any(spans[-1] in c for c in covered):
            lenient += 1
            continue
        if not f.patterns:
            cause = "expression refused: " + next(iter(f.skipped.values()), "?")
        elif hits:
            cause = "found elsewhere / other words"
        else:
            cause = "not found"
        causes[cause] += 1
        misses.append(
            {
                "key": key,
                "forms": forms[:3],
                "cause": cause,
                "annotated": [text[a:b] for a, b in spans],
                "sentence": text,
            }
        )
    n = len(gold)
    report = {
        "voice": VOICE,
        "lexicon": bool(LEXICON),
        "occurrences": n,
        "idioms": len({g[0] for g in gold}),
        "recall_strict": round(strict / n, 4),
        "recall_lenient": round(lenient / n, 4),
        "miss_causes": dict(causes.most_common()),
        "miss_examples": random.Random(3).sample(misses, min(40, len(misses))),
    }
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    (out / "recall_parseme.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(
        json.dumps(
            {k: v for k, v in report.items() if k != "miss_examples"}, indent=2, ensure_ascii=False
        )
    )


if __name__ == "__main__":
    main()
