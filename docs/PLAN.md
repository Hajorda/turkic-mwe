# turkic-mwe: plan

Find idioms, proverbs and set phrases in running Turkic text, in any inflected form.

```python
from turkic_mwe import Finder

finder = Finder("az", ["göz atmaq", "ürəyi yarpaq kimi əsmək"])
for hit in finder.find("Səhər o, qəzetlərə tələsik göz atdı."):
    print(hit.expression, hit.spans)  # göz atmaq [(27, 30), (31, 35)]
```

Status (2026-12-01): M0–M5 built and tested locally (0.1.0.dev0); not published. See
§9 for what changed from this plan and docs/quality.md for measurements. Origin: the matchers built in
[turkic-idioms](https://github.com/Hajorda/turkic-idioms) for SIGTURK 2027 T2 (Turkish,
Azerbaijani, Uzbek), where they mined ~480k usage sentences from FineWeb-2.

---

## 1. Why this library

**The problem.** In Turkic languages one idiom appears in dozens of forms: *göz atmaq* →
*göz atdı*, *gözünü atıb*, *göz atmadan*; *ağız açmak* → *ağzını açtı*. Plain string search
misses most of them; naive prefix search finds wrong ones (*gəlmək* in *gəlinlik*).

**What exists (checked 2026-12-01).**
- [TurkicNLP](https://pypi.org/project/turkicnlp/) (Apache-2.0, pre-alpha): tokenisation,
  Apertium morphology, POS, script conversion for 20+ Turkic languages. Analyses words; does
  not find multi-word expressions.
- PARSEME: verbal-MWE corpora and shared-task systems (Turkish included), not an installable
  finder for idiom lists.
- identify-idioms (English only).

So everyone who needs Turkic idioms in text writes their own regexes. This library is the
missing piece; it does one thing and depends on TurkicNLP where TurkicNLP is better.

**Who it is for.** Corpus linguists and lexicographers (real examples for dictionary
entries), people building idiom benchmarks and training data for LLMs (SIGTURK T2),
language teachers, translation researchers.

## 2. Goals and non-goals

Goals
1. **One API for every language**: idiom list in, hits with character spans out.
2. **Honest quality**: every language ships with a measured precision on a hand-checked
   sample, and the tool to measure it again.
3. **Fast enough for web corpora**: millions of sentences per hour on a laptop, pure Python
   for the fast path.
4. **Dictionary notation understood**: `göz (veya gözünü) dikmek`, `ol(ma)maq`,
   `birinin ... çalmak`, `yaxud`, all-caps headwords.
5. **Explainable**: every hit says which rule accepted each word, so errors can be fixed.

Non-goals
- Deciding literal vs figurative use (a classifier/LLM job; we output candidates + score).
- General NLP (tokenisation beyond our needs, POS, parsing): use TurkicNLP.
- Corpus downloading, LLM labelling, dataset building: stay in the turkic-idioms pipeline.
- Discovering *new* idioms (we find known ones).

## 3. Design

### 3.1 Two-stage matching
```
text ──► sentence split ──► token fold (per language) ──► FAST: anchor index + rule packs
                                                            │  (candidates, recall first)
                                                            ▼
                                       VERIFY (optional): morphology backend (Apertium via
                                       TurkicNLP) re-checks only the candidate sentences
                                                            │
                                                            ▼
                                       Hit(expression, spans, text, score, why)
```
- Stage 1 is the current approach (stem rules + anchor on the rarest stem + gap limits). It
  is cheap and runs on billions of tokens.
- Stage 2 runs only on candidates, so a slow, precise analyser costs little. It removes
  the main error class we measured (a verb stem that starts an unrelated word).
- Both stages are pure functions of (rules, idiom list, text): re-checking stored
  candidates after a rule change needs no re-scan (turkic-idioms design, METHODS.md §2).

### 3.2 Package layout (src layout)
```
src/turkic_mwe/
  __init__.py          Finder, Hit, load_idioms, __version__
  api.py               Finder (compile patterns once; find / find_iter / find_many)
  notation.py          dictionary notation -> canonical form + variants + slots
  normalize/           one module per language: casing, look-alikes, apostrophes, scripts
    tr.py az.py uz.py  (kk.py ug.py later)
  rules/               rule packs: how an idiom word may surface
    base.py            RulePack protocol: stems(word, position) -> WordPattern
    tr.py az.py uz.py
  index.py             anchor index (rarest stem), candidate generation
  match.py             ordered matching with gaps, spans, adjacency
  verify/              optional second stage
    apertium.py        via TurkicNLP (extra: turkic-mwe[apertium])
  score.py             confidence from adjacency, rule types, verifier, gap size
  eval/                hand-checking sheets, precision with confidence intervals, golden sets
  cli.py               `turkic-mwe find|eval|explain`
  data/                small bundled resources (exception lists, golden tests), no copyrighted data
tests/                 unit, golden per language, property-based, parity with turkic-idioms
benchmarks/            speed and precision benchmarks (not shipped)
docs/                  mkdocs site: quickstart, languages, notation, evaluation, adding a language
```

### 3.3 Public API (keep it small; everything else is private `_`)
```python
Finder(lang, idioms, *, max_gap=None, verify=None, adjacency="prefer")
Finder.find(text) -> list[Hit]            # one text or sentence
Finder.find_iter(texts) -> Iterator[Hit]  # streams; no state between texts
Finder.explain(expression, token) -> str  # why a token does / does not match a word
Hit: expression, key, text (sentence), spans [(start, end)], gap_words, score, why
parse_notation(lang, expression) -> Entry(canonical, variants, slots, optional)
load_idioms(path)                         # txt / jsonl / csv with an "expression" column
```
- Types everywhere (`py.typed`), dataclasses frozen, no global state, thread-safe; patterns
  compiled once and picklable (multiprocessing users pass the Finder to workers).
- Errors are explicit: unknown language, empty pattern, unsupported script.

### 3.4 Rule packs (per language)
Each pack is data + small code, documented with examples:
- word classes: verb (infinitive -mak/-mek/-maq/-mək/-moq/-у), noun, fixed word;
- allowed endings: whitelists per class (no word-forming suffixes like -lı/-sız, -lik);
- stem changes: softening (k→ğ/y, q→ğ, p→b, t→d), vowel drop (ağız→ağz), buffer letters;
- case agreement for oblique cases (Turkish already does this: *ortada* ≠ *orta*);
- look-alike exceptions (*görə*, *qədər*, *böyük*, *sonra*);
- normalisation hooks (Uzbek apostrophes incl. backtick; az ə stand-ins; tr circumflex).
Starting points: tr = `sources/tr/morph.py` (most complete), az = `sources/az/corpus.py`,
uz = `sources/uz/corpus.py` from turkic-idioms.

### 3.5 Resources and licensing
- The Turkish root splitter uses TDK headwords in turkic-idioms; **TDK data is copyrighted
  and must not ship.** Replace with an open lexicon (Wiktionary/kaikki, UniMorph, Apertium
  lexicons under their licences) or let users pass their own word list.
- Bundled data = only what we wrote (exception lists, golden sentences) or open data with
  its licence noted in `data/LICENSES.md`.
- Apertium language data is GPL-3.0: never vendored; used only through the optional
  `[apertium]` extra (TurkicNLP downloads it), so the library itself can stay permissive.

## 4. Quality: how we know it works

1. **Golden tests per language** (`tests/golden/<lang>.tsv`): sentence, idiom, must/must-not
   match, why. Every bug found becomes a row (e.g. *gəlinlik* must not match *gəlmək*).
   Native-checked before 1.0; marked `reviewed: false` until then.
2. **Measured precision**: `turkic-mwe eval sample` draws N random hits from a corpus into a
   CSV; a person marks them; `turkic-mwe eval score` gives precision with a 95% Wilson
   interval, per language and per rule version. Published in `docs/quality.md`.
3. **Recall**: on PARSEME Turkish (VMWE annotations) and on hand-annotated sentences that
   contain known idioms; reported next to precision.
4. **Parity**: before replacing a matcher in turkic-idioms, run old and new on the same
   sample; differences are listed and each one is accepted or fixed.
5. **Property-based tests** (hypothesis): normalisation is idempotent; a hit's spans are
   inside the text and in order; folding never changes string length where spans depend on it.
6. **Speed benchmark** (`benchmarks/`): sentences/second for 20k idioms on 100k sentences;
   regressions > 20% fail CI on the benchmark job.

Targets for 1.0: tr, az, uz with ≥ 90% precision (Wilson lower bound ≥ 85%) on 300-hit
samples, recall reported, ≥ 1M sentences/hour/core for the fast stage.

## 5. Engineering practices

| Area | Choice | Why |
|---|---|---|
| Python | ≥ 3.10, tested on 3.10–3.13 | wide adoption, modern typing |
| Build | `pyproject.toml`, hatchling, src layout | standard, no setup.py |
| Env | uv | fast, lockfile for dev |
| Lint/format | ruff (lint + format), line length 100 | one tool |
| Types | mypy --strict on src (or pyright) | public API must be typed |
| Tests | pytest + hypothesis + coverage (≥ 90% on src) | |
| CI | GitHub Actions: lint, types, tests matrix (3.10–3.13 × linux/macOS), docs build | |
| Versioning | SemVer; 0.x until the API is stable; CHANGELOG.md (Keep a Changelog) | users can trust upgrades |
| Release | tag → GitHub Actions → PyPI via **trusted publishing** (no tokens stored) | safe |
| Docs | mkdocs-material on GitHub Pages; every public function has a docstring + example | |
| Licence | Apache-2.0 (proposal; owner decides) | permissive, matches TurkicNLP |
| Community | README, CONTRIBUTING (adding a language), CODE_OF_CONDUCT, issue templates | |
| Citation | CITATION.cff + the paper once out | researchers cite it |
| Security | no network at import or find time; dependencies minimal (stdlib only for the core) | trustworthy in pipelines |
| Data | no data files in git except small tests; fixtures generated or tiny | small repo |

Commit rules: small commits, clear messages (summary + what/why), no AI attribution, the
owner's git identity; `main` always green; feature branches + PRs once others contribute.

## 6. Milestones

Each milestone ends with: tests green, docs updated, CHANGELOG entry, a tag.

| # | Milestone | Content | Done when |
|---|---|---|---|
| M0 | Skeleton (½ day) | pyproject, src layout, CI, ruff/mypy/pytest, README, LICENSE, empty API with types | CI green on an empty `Finder` |
| M1 | Core + Azerbaijani (1–2 days) | normalize/az, notation parser, rules/az, index, match, Hit, `find` | golden az tests pass; parity with turkic-idioms az miner on 10k sentences |
| M2 | Turkish + Uzbek (2 days) | port tr morph (case agreement, softening, vowel drop) without TDK data; uz (apostrophes incl. backtick) | golden tr/uz tests; parity runs; open root lexicon decided |
| M3 | Evaluation tools (1 day) | `eval sample/score`, Wilson intervals, `explain`, docs/quality.md with current numbers | numbers for tr/az/uz published |
| M4 | Verifier (1–2 days + measuring) | `verify/apertium.py` via TurkicNLP extra; score uses it | precision before/after on the same samples; keep only if it helps |
| M5 | 0.1.0 release (1 day) | docs site, CONTRIBUTING, CITATION, PyPI trusted publishing | `pip install turkic-mwe` works; quickstart runs |
| M6 | turkic-idioms uses it | replace the three matchers behind adapters, one language at a time, with the owners' OK | dataset numbers unchanged or explained |
| M7 | Kazakh, Uyghur (weeks; native help) | Cyrillic kk rules (-у infinitive), Arabic-script ug (normalisation, RTL spans) | each marked experimental until measured |

Total to 0.1.0 (tr, az, uz): about 7–9 working days, plus native checks.

## 7. Risks and answers

| Risk | Answer |
|---|---|
| Precision differs by language | publish per-language numbers; experimental flag below target |
| TDK data inside the Turkish rules | replace with an open lexicon before any release (M2) |
| Apertium install (hfst, no Windows wheels) and GPL | optional extra only; core stays pure Python |
| TurkicNLP is pre-alpha and may change | pin versions in the extra; verifier is optional |
| Scope creep (becoming a general NLP toolkit) | non-goals in §2; reject features outside "find known expressions" |
| Maintenance after release | small API, good tests, "adding a language" guide so others contribute packs |
| Turkish/Uzbek matchers belong to other sessions in turkic-idioms | port by copying with attribution; switch turkic-idioms only with their OK (M6) |

## 8. Decisions needed from the owner

- D1 Licence: **Apache-2.0** (decided 2026-12-01).
- D2 Name: `turkic-mwe` (free on PyPI, 2026-12-01) or another.
- D3 GitHub: public now, or private until 0.1.0.
- D4 Open lexicon for Turkish roots: kaikki/Wiktionary (CC BY-SA, as data file) or user-supplied only.
- D5 Who checks golden tests per language (native speakers).

## 9. Build log: what changed from the plan (2026-12-01)

- **Layout:** one module per language (`languages/<lang>.py`) holds both its text folding
  and its rules, instead of separate `normalize/` and `rules/` folders: the two halves are
  small and always change together.
- **Offsets:** folding works per grapheme cluster and records the original span of every
  output character, so spans stay exact through NFD input, apostrophe removal and Cyrillic
  -> Latin conversion (property-tested).
- **Placeholders:** only a *leading* placeholder (*birinin*, *birovning*) becomes free;
  inside an expression it stays literal (the parity check showed *dünya birinin olmak* ->
  "dünya … olmak" matching *Dünya Şampiyonu olduğuna*).
- **Specificity:** turkic-idioms refused expressions with fewer than 7 stem letters, so it
  never mined *göz atmaq*. Here it is a parameter (`min_letters`, default 4).
- **Azerbaijani short verbs:** stems of ≤ 3 letters need a real verb ending; verb-derived
  nouns are rejected. This removed the old miner's main false-match class (*gəlinlik*).
- **Tiny words:** Turkish one-letter words (*o*, *a*) inside proverbs become an allowed gap
  instead of refusing the proverb (only with 3+ real words left).
- **Verifier:** built and measured; useful as an opt-in for Turkish, not for Azerbaijani
  (analyser coverage). Uzbek not measured.
- **Docs site (mkdocs):** deferred; the README, docs/quality.md and CONTRIBUTING.md cover
  the content for now.

- **Measured follow-ups (same day):** Turkish recall on PARSEME (95.7%), Uzbek verb rule,
  causative-only `voice="same"` default (a passive-refusing first version removed mostly
  correct hits), Turkish without a word list (same recall), Uzbek verifier (apostrophe fix).

Milestones: M0 ✅ M1 ✅ M2 ✅ (Turkish lexicon is injected, TDK not bundled) M3 ✅ M4 ✅
(measured) M5 ✅ locally (wheel builds, installs clean, tests pass on 3.10–3.13; PyPI and
GitHub wait for D1–D3). M6 (turkic-idioms uses the library) and M7 (kk, ug) not started.
