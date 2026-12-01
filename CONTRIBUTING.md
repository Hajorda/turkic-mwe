# Contributing

Thanks for helping. The library does one thing: find *known* expressions in text, with
spans and a score. Changes outside that scope (literal/figurative decisions, corpus
downloads, LLM calls) belong in other projects.

## Set up

```bash
uv sync --group dev
uv run pytest && uv run ruff check && uv run ruff format --check && uv run mypy
```

## Fixing a wrong or missed match

1. Add the sentence to `tests/golden/<lang>.tsv` (expression, sentence, `yes`/`no`, the
   expected `matched` text, a short note). Run the tests: the new row should fail.
2. Fix the rule in `src/turkic_mwe/languages/<lang>.py`. `finder.explain(expr, token)` shows
   which rule accepts or rejects a token.
3. Check you did not break other forms: the golden file, the word-rule tests, and, if you
   have the data, `benchmarks/parity.py` (agreement with the turkic-idioms miners).
4. A bug you know but cannot fix yet: add it as `known_error` (an expected failure).

## Adding a language

A language is one module in `src/turkic_mwe/languages/` with a `Language` subclass:

- `fold(text)`: lowercase and canonical letters (and script conversion) **with offsets**,
  built with `turkic_mwe.fold.fold` and a per-character function; spans depend on it.
- `key(expression)`: a dictionary expression as plain lowercase words.
- `or_words`, `placeholders`: the notation of the language's dictionaries.
- `compile(words, min_letters)`: one `WordRule` per word (`prefixes`, `matches`,
  `describe`, and `kind`/`lemma_ok` for the optional verifier).

Then register it in `languages/__init__.py`, add `tests/golden/<lang>.tsv` (at least 20
rows, checked by a native speaker) and unit tests, and measure precision on a 300-hit
sample (`turkic-mwe eval-sample`). Record the numbers in `docs/quality.md`. A language
without native-checked golden rows is released as experimental.

## Data and licences

Never add copyrighted data (dictionary contents, TDK lists). Bundled data must be your own
or openly licensed, with the licence noted. Apertium data (GPL) is only downloaded at
runtime through the optional extra, never committed.

## Commits

Small commits with a summary line and what/why. Every change keeps `main` green.
