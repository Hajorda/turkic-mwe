# Changelog

All notable changes. The format follows [Keep a Changelog](https://keepachangelog.com/) and
versions follow [Semantic Versioning](https://semver.org/) (0.x: the API may still change).

## [Unreleased]

## [0.1.0] - 2026-12-01

First release (alpha). Turkish, Azerbaijani and Uzbek; language packs not yet reviewed by
native speakers (docs/quality.md).

### Added
- `voice` option (default `"same"`): causative forms are refused as another idiom; passives
  always match. `--voice` on the CLI.
- Turkish verb endings found by measuring recall on PARSEME (negative present, *-sin*,
  *-DIk*, negative ability, vowel loss before *-yor*): recall 94.7% -> 96.4% (95.7% with
  the default voice).
- Uzbek: short verb stems need a real verb ending, longer endings allowed, verb-derived
  nouns refused; quote marks are no longer part of words.
- Verifier: Uzbek lemmas with ʻ compared correctly; measured for all three languages.
- Benchmarks: `recall_parseme.py`, `compare_options.py`; 68 golden sentences in all.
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
