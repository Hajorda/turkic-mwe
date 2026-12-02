# Changelog

All notable changes. The format follows [Keep a Changelog](https://keepachangelog.com/) and
versions follow [Semantic Versioning](https://semver.org/) (0.x: the API may still change).

## [Unreleased]

## [0.1.2] - 2026-12-02

### Added
- `Finder(two_word_gap=...)` and CLI `--two-word-gap`: words allowed *inside two-word
  expressions only*. `0` requires the two words to be next to each other. Default unchanged
  (1). Found in turkic-idioms web text: *at gibi* matched "At olabileceği gibi bir ayı da
  olabilir", *göz kesilmek* matched "göz ağrınızın kesildiğini"; about 4 in 5 sampled gap-1
  hits of Turkish two-word idioms were not the idiom. PARSEME-TR strict recall on two-word
  idioms: 95.9% (gap 1, default) → 93.9% (gap 0).

## [0.1.1] - 2026-12-02

Fixes from an independent review. Hits can change: some false matches are gone and a few
spellings now match that did not.

### Fixed
- Turkish: a long verb stem no longer accepts any ending (*Para kazanqwerty* is not a form
  of *para kazanmak*); endings must be known ones. PARSEME recall 95.6% strict (was 95.7%).
- Notation: `kafa (veya baş) tutmak` can replace the first word; `a/ b/ c` with three or more
  alternatives; combination limits are larger and a cut is reported (`Finder.truncated`,
  a warning) instead of silent.
- Azerbaijani: *-asan/-əsən/-müsən* endings; *baş*, *göz*, *əl* are no longer "function
  words" (*baş vermək* was refused).
- Uzbek: nouns match the whole word plus noun endings, not a truncated prefix (*Kitobxon*,
  *Yuradi*, *Boshqa* no longer match *kitob*, *yurak*, *bosh*); possessive forms still match.
- Text: soft hyphens, zero-width and bidi characters inside words; fullwidth letters;
  apostrophes in Turkish; sentences split at line breaks; very long sentences are cut to a
  window around the hit; one expression no longer gives overlapping duplicate hits.
- `Finder("az", "göz atmaq")` (a string instead of a list) raises `TypeError`; refused
  expressions give a warning.
- `min_letters` counts stem letters in all languages; default 4 (was 5).
- Verifier: per-instance bounded cache; the docstring says a hit can be confirmed by the
  words the analyser knows.

### Known limits
- *Yol alarmı* (alarm + possessive) still matches *yol almak*: the verifier can reject it.
- Parity numbers in docs/quality.md are from 0.1.0 (the old miners they compare with were
  replaced in turkic-idioms by this library).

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
