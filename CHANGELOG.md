# Changelog

All notable changes. The format follows [Keep a Changelog](https://keepachangelog.com/) and
versions follow [Semantic Versioning](https://semver.org/) (0.x: the API may still change).

## [Unreleased]

### Added
- Apache-2.0 licence (LICENSE, NOTICE) and package metadata.
- Release workflow: a version tag builds, checks and publishes to PyPI by trusted
  publishing (no stored tokens); TestPyPI can be tried first by hand.
- `Finder(lang, expressions).find(text)`: inflection-aware matching for Turkish,
  Azerbaijani and Uzbek, with spans into the original text, sentence, gap, score and the
  rule behind each word; `find_iter`, `explain`, `skipped`.
- Text folding with exact offsets (lowercase, Turkic İ/ı, schwa stand-ins, Cyrillic
  look-alikes, every Uzbek apostrophe form, Cyrillic Uzbek and Azerbaijani input).
- Dictionary notation: alternatives (`veya`, `yoki`, `yaxud`, bare parentheses, slashes),
  optional words, in-word optional letters, `...` slots, leading placeholders.
- Evaluation: `sample`, `write_sheet`, `score` with Wilson intervals; CLI `find`,
  `explain`, `eval-sample`, `eval-score`, `languages`.
- Optional `ApertiumVerifier` (extra `[apertium]`, via TurkicNLP).
- Golden tests per language, property tests on offsets, parity benchmark against the
  turkic-idioms miners (`benchmarks/parity.py`); measurements in `docs/quality.md`.
