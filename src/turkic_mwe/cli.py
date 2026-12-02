"""Command line: `turkic-mwe find | explain | eval-sample | eval-score | languages`.

turkic-mwe find --lang az --expressions idioms.txt < corpus.txt      # one text per line
turkic-mwe find --lang az -e "göz atmaq" --jsonl corpus.txt
turkic-mwe explain --lang az -e "göz atmaq" gözlədi
turkic-mwe eval-sample --lang az --expressions idioms.txt corpus.txt -n 300 -o check.csv
turkic-mwe eval-score check.csv
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from collections.abc import Iterator
from pathlib import Path

from . import Finder, __version__, load_expressions
from .languages import NAMES, SUPPORTED


def _lines(paths: list[str]) -> Iterator[str]:
    if not paths or paths == ["-"]:
        yield from (line.rstrip("\n") for line in sys.stdin)
        return
    for p in paths:
        with Path(p).open(encoding="utf-8") as f:
            yield from (line.rstrip("\n") for line in f)


def _finder(args: argparse.Namespace) -> Finder:
    exprs = list(args.expression or [])
    if args.expressions:
        exprs += load_expressions(args.expressions)
    if not exprs:
        sys.exit("give expressions with -e EXPR (repeatable) or --expressions FILE")
    with warnings.catch_warnings():  # the notes below say the same
        warnings.simplefilter("ignore")
        f = Finder(
            args.lang,
            exprs,
            lexicon=args.lexicon,
            max_gap=args.max_gap,
            two_word_gap=args.two_word_gap,
            min_letters=args.min_letters,
            voice=args.voice,
        )
    if f.truncated:
        print(
            f"note: {len(f.truncated)} expression(s) had too many forms; some unused",
            file=sys.stderr,
        )
    if f.skipped:
        print(
            f"note: {len(f.skipped)} expression(s) skipped, e.g. {next(iter(f.skipped.items()))}",
            file=sys.stderr,
        )
    return f


def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--lang", required=True, choices=SUPPORTED)
    p.add_argument("-e", "--expression", action="append", help="an expression (repeatable)")
    p.add_argument("--expressions", help="file: .txt (one per line), .jsonl or .csv")
    p.add_argument("--lexicon", help="Turkish headword list (one word per line)")
    p.add_argument("--max-gap", type=int)
    p.add_argument("--two-word-gap", type=int, help="gap for two-word expressions only")
    p.add_argument("--min-letters", type=int, default=4)
    p.add_argument(
        "--voice",
        choices=["same", "any"],
        default="same",
        help="same: refuse causative forms (default); any: allow them",
    )


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="turkic-mwe", description=__doc__.splitlines()[0])
    ap.add_argument("--version", action="version", version=f"turkic-mwe {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("find", help="find expressions in texts (one text per input line)")
    _common(f)
    f.add_argument("inputs", nargs="*", help="text files (default: stdin)")
    f.add_argument("--jsonl", action="store_true", help="one JSON object per hit")

    x = sub.add_parser("explain", help="why a token is / is not a form of each word")
    _common(x)
    x.add_argument("token")

    s = sub.add_parser("eval-sample", help="random hits into a CSV sheet for checking")
    _common(s)
    s.add_argument("inputs", nargs="*")
    s.add_argument("-n", type=int, default=300)
    s.add_argument("--seed", type=int, default=13)
    s.add_argument("-o", "--out", default="check.csv")

    c = sub.add_parser("eval-score", help="precision of a filled sheet (Wilson 95%%)")
    c.add_argument("sheet")

    sub.add_parser("languages", help="supported languages")
    args = ap.parse_args(argv)

    if args.cmd == "languages":
        for code in SUPPORTED:
            print(f"{code}\t{NAMES[code]}")
    elif args.cmd == "find":
        finder = _finder(args)
        for i, hit in finder.find_iter(_lines(args.inputs)):
            if args.jsonl:
                print(json.dumps({"line": i + 1, **hit.to_dict()}, ensure_ascii=False))
            else:
                print(f"{i + 1}\t{hit.expression}\t{hit.matched}\t{hit.sentence}")
    elif args.cmd == "explain":
        finder = _finder(args)
        for expr in {p.expression for p in finder.patterns} | set(finder.skipped):
            print(finder.explain(expr, args.token))
    elif args.cmd == "eval-sample":
        from .evaluation import sample, write_sheet

        finder = _finder(args)
        rows = sample((h for _, h in finder.find_iter(_lines(args.inputs))), args.n, args.seed)
        print(f"{len(rows)} rows -> {write_sheet(rows, args.out)}; fill 'correct' with y/n/?")
    elif args.cmd == "eval-score":
        from .evaluation import score

        print(json.dumps(score(args.sheet), indent=2))


if __name__ == "__main__":
    main()
