# CLAUDE.md: rules for working in this repo

A small library: find known Turkic idioms/proverbs in running text. Read `docs/PLAN.md`
first (goals, non-goals, design, milestones, decisions still open).

## Scope
- Do one thing: find *known* expressions in text, with spans and a score. Anything else
  (literal/figurative decisions, corpus downloads, LLM calls, dataset building) is out of
  scope (PLAN §2). Say no to features outside it.
- Keep the public API small (PLAN §3.3); everything else is private (`_name`).

## Code
- Python ≥ 3.10, `from __future__ import annotations`, src layout, typed (`py.typed`),
  ruff (line length 100) and mypy --strict must pass.
- Core is pure Python with no runtime dependencies; optional features are extras
  (`[apertium]`). No network access at import or find time.
- One module per language under `languages/` (text folding + rules); adding a language
  must not change another language's results (golden tests prove it).
- Never ship copyrighted data (e.g. TDK). Bundled data is ours or open with its licence
  recorded in `src/turkic_mwe/data/LICENSES.md`. Apertium data (GPL) is never vendored.

## Quality
- Every bug found becomes a golden test row (`tests/golden/<lang>.tsv`, must / must-not).
- A change to matching rules reruns the parity check and the precision sample of the
  affected language; numbers go to `docs/quality.md` with the date.
- Before saying done: `uv run pytest`, `uv run ruff check`, `uv run mypy src` all pass.

## Porting from turkic-idioms
- The source matchers are in `../turkic-idioms/src/turkic_idioms/sources/{tr,az,uz}/`.
  Copy and adapt here (credit in the module docstring); never edit that repo from here.
  Switching turkic-idioms to this library happens there, with its language owners' OK.

## Git
- Commit as the owner's configured git identity. No AI attribution in commits or PRs.
- Commit only when the owner asks. Small commits; message = summary line + what/why.
- `main` stays green. Never commit data, caches, `.venv`, credentials.
