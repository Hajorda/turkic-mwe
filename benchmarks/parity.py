"""Parity: turkic-mwe vs the turkic-idioms matchers on the same real sentences.

Run with the turkic-idioms environment (it has the old code and the data):

    ../turkic-idioms/.venv/bin/python benchmarks/parity.py --lang az --n 3000

For every sentence both find the set of expressions present; the report counts sentences
where they agree, and lists differences (old-only / new-only) with examples, so each one
can be accepted (an intended change) or fixed. Also times both. Output: benchmarks/out/.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
IDIOMS = HERE.parent.parent / "turkic-idioms"

from turkic_mwe import Finder  # noqa: E402


def sentences(lang: str, n: int, seed: int) -> list[str]:
    """Real web sentences from the turkic-idioms master table (mined hits + others)."""
    rows = [json.loads(x) for x in (IDIOMS / f"data/processed/{lang}/idioms.jsonl").open()]
    pool = [e["text"] for r in rows for e in r["examples"] if e.get("source") == "fineweb2"]
    pool = list(dict.fromkeys(pool))
    return random.Random(seed).sample(pool, min(n, len(pool)))


def old_az(sents: list[str]):
    from turkic_idioms.sources.az import corpus

    pats = corpus.load_patterns()
    index = corpus.build_index(pats)
    keys = [p.key for p in pats]

    def run(s: str) -> set[str]:
        return {pats[pid].key for pid, _ in corpus.find(corpus.az_clean(s), pats, index)}

    return keys, run


def old_uz(sents: list[str]):
    from turkic_idioms.sources.uz import corpus
    from turkic_idioms.text.uz import uz_clean

    pats = corpus.load_patterns()
    index = corpus.build_index(pats)
    keys = [p.key for p in pats]

    def run(s: str) -> set[str]:
        return {pats[pid].key for pid, _ in corpus.find(uz_clean(s), pats, index)}

    return keys, run


TR_FORM_KEY: dict[str, str] = {}  # every spelling the old Turkish miner searched -> key


def old_tr(sents: list[str]):
    from turkic_idioms.sources.tr import corpus
    from turkic_idioms.text.tr import clean, match_key
    from turkic_idioms.text.variants import expand

    pats = corpus.load_patterns()
    matcher = corpus.Matcher(pats)
    # the same spellings load_patterns() builds patterns from (variants + notation)
    for line in (IDIOMS / "data/processed/tr/idioms.jsonl").open():
        r = json.loads(line)
        if r["type"] not in corpus.TYPES:
            continue
        for form in [r["expression"], *r["variants"]]:
            if "..." in form or "…" in form:
                continue
            for alt in expand(clean(form), ("veya", "ya da")) or {form}:
                TR_FORM_KEY.setdefault(match_key(alt), r["key"])

    def run(s: str) -> set[str]:
        return {pats[pid].key for pid, *_ in corpus.find_in_doc(s, matcher)}

    return sorted(TR_FORM_KEY), run


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", required=True, choices=["tr", "az", "uz"])
    ap.add_argument("--n", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    sents = sentences(a.lang, a.n, a.seed)
    keys, old = {"az": old_az, "uz": old_uz, "tr": old_tr}[a.lang](sents)
    lexicon = IDIOMS / "data/raw/tr/kaggle_tdk/headwords.txt" if a.lang == "tr" else None
    t0 = time.perf_counter()
    finder = Finder(a.lang, keys, lexicon=lexicon, min_letters=7 if a.lang != "tr" else 0)
    t_build = time.perf_counter() - t0
    print(
        f"{a.lang}: {len(sents):,} sentences, {len(keys):,} expressions "
        f"({len(finder.patterns):,} patterns, {len(finder.skipped):,} skipped); "
        f"built in {t_build:.1f}s",
        flush=True,
    )

    t0 = time.perf_counter()
    old_res = [old(s) for s in sents]
    t_old = time.perf_counter() - t0
    t0 = time.perf_counter()

    def key_of(expr: str) -> str:
        return TR_FORM_KEY.get(expr, expr)

    new_res = [{key_of(h.expression) for h in finder.find(s)} for s in sents]
    t_new = time.perf_counter() - t0

    agree, only_old, only_new = 0, Counter(), Counter()
    examples: dict[str, list] = {"old_only": [], "new_only": []}
    for s, o, n in zip(sents, old_res, new_res, strict=True):
        if o == n:
            agree += 1
        for k in o - n:
            only_old[k] += 1
            if len(examples["old_only"]) < 25:
                examples["old_only"].append({"expression": k, "sentence": s})
        for k in n - o:
            only_new[k] += 1
            if len(examples["new_only"]) < 25:
                examples["new_only"].append(
                    {
                        "expression": k,
                        "sentence": s,
                        "hits": [h.matched for h in finder.find(s) if key_of(h.expression) == k],
                    }
                )
    report = {
        "lang": a.lang,
        "sentences": len(sents),
        "expressions": len(keys),
        "skipped_by_new": len(finder.skipped),
        "skipped_reasons": dict(Counter(finder.skipped.values())),
        "sentences_agree": agree,
        "agree_share": round(agree / len(sents), 4),
        "hits_old": sum(map(len, old_res)),
        "hits_new": sum(map(len, new_res)),
        "old_only": sum(only_old.values()),
        "new_only": sum(only_new.values()),
        "seconds_old": round(t_old, 2),
        "seconds_new": round(t_new, 2),
        "sentences_per_s_new": round(len(sents) / t_new),
        "examples": examples,
    }
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    (out / f"parity_{a.lang}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps({k: v for k, v in report.items() if k != "examples"}, indent=2))


if __name__ == "__main__":
    main()
