# Quality: what was measured, and how

All numbers are from 2026-12-01 on real web sentences (FineWeb-2, the sentences the
turkic-idioms pipeline mined), unless a row says otherwise. Re-run the measurements with
the commands at the end; update this page with the date when rules change.

## 1. Agreement with the turkic-idioms miners (parity)

The library replaces three hand-written miners. On the same 3,000 random sentences per
language, both were run with the same expression lists (`benchmarks/parity.py`):

| Language | Same result per sentence | Hits old / new | Old only | New only | Speed, new (1 core) |
|---|---|---|---|---|---|
| Turkish | 99.2% | 6,372 / 6,361 | 17 | 6 | ~6,700 sentences/s |
| Azerbaijani | 97.4% | 5,024 / 4,952 | 81 | 9 | ~6,400 sentences/s |
| Uzbek | 99.8% | 4,289 / 4,288 | 4 | 3 | ~9,600 sentences/s |

Every difference was looked at (25-sentence samples):
- **Azerbaijani old-only** are false matches of the old miner that the library's stricter
  short-verb rule removes: *gəlinlik* for *gəlmək*, *sovet* for *sovmaq*, *bulyonunu* for
  *bulmaq*, *əsgərin* for *əsmək*, *yerə* for *yemək*, *verici* for *vermək*. No real verb
  form was lost in the sample after adding the optative, imperative, future and negative
  present endings.
- **New-only** are mostly better text handling: Cyrillic letters inside Latin words
  (*әmәlә*), dictionary entries written in Cyrillic, leading placeholders
  (*birinin kapısını çalmak* finds *Komşunun kapısını çaldık*).
- **Turkish old-only** are mostly an artefact of the comparison (one spelling belongs to
  several dictionary rows, so the row reported can differ).

Speed: ~23–35 million sentences per hour per core for the fast stage, far above the plan's
target of 1 million.

## 2. Precision of the fast stage

The old Azerbaijani miner was measured at about 80–86% precision on hand-checked samples
(turkic-idioms METHODS.md §2). The library keeps its correct hits and removes about 1.6% of
all hits that were false (81 of 5,024 per 3,000 sentences), so its precision is higher by
about that much. A fresh 300-hit sample per language with a native speaker is the next step
(`eval-sample`, below); until then the language packs are marked unreviewed.

## 3. The optional Apertium verifier

`ApertiumVerifier` checks candidate hits with Apertium morphology (through TurkicNLP).
Measured on the same 3,000 sentences per language:

| Language | Hits | Confirmed | Rejected | No verdict | Rejections correct (sample of 30) |
|---|---|---|---|---|---|
| Turkish | 6,727 | 6,399 | 314 (4.7%) | 14 | ~22 of 30 |
| Azerbaijani | 5,278 | 3,109 | 220 (4.2%) | 1,949 | ~13 of 30 |

- **Turkish:** worth using when precision matters more than recall: it removes ~3% of hits
  that are false (*göz altı* for *göz almak*, *elektrik kesintilerinin* for *elektriği
  kesmek*, causative look-alikes such as *ele geçirmiş* for *ele geçmek*) and loses ~1% that
  are correct (*değil mi*, quoted idioms).
- **Azerbaijani:** not recommended: the analyser does not know many common forms (*gəlir*,
  *atdı*, *gözünə*) and lacks verb readings for others (*ala*, *boğa*), so it rejects about as
  many true hits as false ones.
- **Uzbek:** not measured yet.

What made it usable (each found by reading rejections): analysers keep voice, negation and
ability in tags (`tut<pass>` for *tutul-*, `getir<abil><neg>` for *getireme-*), so a stem may
be the lemma plus such a suffix; the Azerbaijani analyser writes *ayak* for *ayaq*; Turkish
circumflex letters (*inkâr*) must be plain for the analyser.

## 4. Known errors (golden tests)

`tests/golden/<lang>.tsv` lists sentences that must or must not match. Errors we know but
have not fixed are rows marked `known_error` (expected failures); a fix turns them into a
test failure until the row is updated, so no fix goes unnoticed. Current known error:
*xarabı çıxmaq* matching *xarab qəpik çıxarıb* (a causative verb).

## 5. How to measure again

```bash
# agreement with turkic-idioms (needs that repo next to this one, with its data)
../turkic-idioms/.venv/bin/python benchmarks/parity.py --lang az --n 3000

# precision by hand
turkic-mwe eval-sample --lang az --expressions idioms.txt corpus.txt -n 300 -o check.csv
# fill the 'correct' column with y / n / ?
turkic-mwe eval-score check.csv      # precision with a 95% Wilson interval
```
