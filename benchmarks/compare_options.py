"""Compare two Finder settings on the same real sentences (what one finds and the other not).

    .venv/bin/python benchmarks/compare_options.py --lang tr --b voice=same
    .venv/bin/python benchmarks/compare_options.py --lang tr --b lexicon=none

Setting A is the default (Turkish with the TDK headword list when available); B changes
one option. Hits only in A / only in B are counted and sampled, so a person can judge
which side is right. Sentences: FineWeb-2 hits of the turkic-idioms master tables.
Output: benchmarks/out/compare_<lang>_<option>.json.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
IDIOMS = HERE.parent.parent / "turkic-idioms"

from turkic_mwe import Finder  # noqa: E402

LEXICON = IDIOMS / "data/raw/tr/kaggle_tdk/headwords.txt"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", required=True, choices=["tr", "az", "uz"])
    ap.add_argument("--b", required=True, help="option=value for setting B")
    ap.add_argument("--n", type=int, default=3000)
    a = ap.parse_args()
    rows = [json.loads(x) for x in (IDIOMS / f"data/processed/{a.lang}/idioms.jsonl").open()]
    exprs = [r["expression"] for r in rows if r["type"] in ("idiom", "proverb", "formula")]
    pool = [e["text"] for r in rows for e in r["examples"] if e.get("source") == "fineweb2"]
    sents = random.Random(11).sample(list(dict.fromkeys(pool)), a.n)

    base: dict[str, object] = {"lexicon": LEXICON} if a.lang == "tr" else {}
    key, _, value = a.b.partition("=")
    other = dict(base)
    other[key] = [] if value == "none" else value
    res = {}
    for name, kw in (("A", base), ("B", other)):
        t0 = time.perf_counter()
        f = Finder(a.lang, exprs, **kw)  # type: ignore[arg-type]
        res[name] = [{(h.expression, h.spans): h.matched for h in f.find(s)} for s in sents]
        print(
            f"{name} {kw if name == 'B' else 'default'}: "
            f"{sum(map(len, res[name])):,} hits, {time.perf_counter() - t0:.1f}s",
            flush=True,
        )
    only = {"A": [], "B": []}
    for s, ha, hb in zip(sents, res["A"], res["B"], strict=True):
        for k in ha.keys() - hb.keys():
            only["A"].append({"expression": k[0], "matched": ha[k], "sentence": s})
        for k in hb.keys() - ha.keys():
            only["B"].append({"expression": k[0], "matched": hb[k], "sentence": s})
    rng = random.Random(5)
    report = {
        "lang": a.lang,
        "b": a.b,
        "sentences": a.n,
        "hits_a": sum(map(len, res["A"])),
        "hits_b": sum(map(len, res["B"])),
        "only_a": len(only["A"]),
        "only_b": len(only["B"]),
        "sample_only_a": rng.sample(only["A"], min(30, len(only["A"]))),
        "sample_only_b": rng.sample(only["B"], min(30, len(only["B"]))),
    }
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    (out / f"compare_{a.lang}_{key}.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2)
    )
    print(json.dumps({k: v for k, v in report.items() if not k.startswith("sample")}))


if __name__ == "__main__":
    main()
