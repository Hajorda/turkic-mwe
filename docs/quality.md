# Quality: what was measured, and how

Numbers are from 2026-12-01 (0.1.0) except recall, re-measured on 2026-12-02 for 0.1.1;
the parity table is 0.1.0 (Uzbek nouns changed in 0.1.1: stricter, parity not repeated), on real text, with the library's defaults (`voice="same"`,
`min_letters=4`, Turkish with the TDK headword list unless stated). Re-run the measurements
with the commands at the end; update this page with the date when rules change.

| | Turkish | Azerbaijani | Uzbek |
|---|---|---|---|
| Recall on hand-annotated idioms (PARSEME) | **95.6%** (97.8% lenient) | not measured (no annotated corpus) | not measured |
| Hits that differ from the old miner, and why | §2 | §2 | §2 |
| Golden sentences (must / must-not match) | 22 | 25 | 21 |
| Optional morphology check: rejections correct | ~22/30 | ~13/30 (not recommended) | ~22/30 |
| Speed, fast stage, 1 core | ~4,500–6,700 sentences/s | ~5,700–6,400 | ~7,400–9,600 |
| Native-speaker review | pending | pending | pending |

## 1. Recall: Turkish, PARSEME 1.2

PARSEME-TR annotates verbal idioms in newspaper sentences. Gold: the 2,606 annotated uses
of the 655 idioms that also have a dictionary entry; the library gets the *dictionary*
forms, as a user would (`benchmarks/recall_parseme.py`). A use counts as found when all
annotated words are inside one hit (strict) or at least the verb is (lenient).

| Setting | Strict | Lenient |
|---|---|---|
| first version (old miner's rules) | 94.7% | 97.0% |
| + verb endings found from the misses | 96.4% | 98.7% |
| **default** (`voice="same"`, causatives refused; 0.1.1) | **95.6%** | **97.8%** |
| default, **without** a headword list | 95.6% | 97.8% |

The misses showed endings the old rules lacked: negative present (*vermiyor*), the *-sin*
imperative (*versinler*), the *-DIk* participle (*vardıkları*, *çıktıktan*), negative ability
(*alamıyor*), and the final vowel of a verb lost before *-yor* (*oyna-* → *oynuyor*,
*sağla-* → *sağlıyor*). What is still missed: PARSEME's long gaps between idiom words, agent
nouns it annotates (*yön verici*), and case changes (*adımların atılması*). Caveat: only
idioms that could be linked to a dictionary entry are in the gold set, which may favour
forms close to the dictionary.

## 2. Differences from the turkic-idioms miners (parity)

Same 3,000 random FineWeb-2 sentences per language, same expression lists
(`benchmarks/parity.py`). Each kind of difference was sampled (25–30 hits) and judged.

| | Same result | Hits old / new | Old only | New only |
|---|---|---|---|---|
| Turkish | 94.9% | 6,372 / 6,296 | 122 | 46 |
| Azerbaijani | 95.8% | 5,024 / 4,896 | 137 | 9 |
| Uzbek | 89.6% | 4,289 / 4,355 | 143 | 209 |

Every difference comes from a measured change:
- **Short verb stems need a real verb ending** (az, uz). Removed old false matches:
  *gəlinlik* (gəl-), *sovet* (sov-), *əsgərin* (əs-), *yerə* (ye-); *boshqa* (bos-), *bilan*
  (bil-), *uchun* (uch-), *Bernard* (ber-), *kelinchak* (kel-), *ko'rgazma* (ko'r-). In the
  samples, ~24 of 25 removed Uzbek hits and all checked Azerbaijani ones were false.
- **Longer and missing verb endings** (tr, uz): *javob berishdan*, *chiqqanmiz*, *e'tibor
  beryapsizmi*, *izin vermiyor*, *hoşuna gitmiyor*, *teslim ettikleri*; ~18–20 of 25 new hits
  were right.
- **Causatives refused by default** (`voice="same"`, all three): §3.
- **Better text handling**: Cyrillic letters inside Latin words (*әmәlә*), dictionary entries
  written in Cyrillic, quote marks written as apostrophes (*‘Achchiqni*), leading
  placeholders (*birinin kapısını çalmak* → *Komşunun kapısını çaldık*).
- Turkish *old only* also contains an artefact of the comparison (one spelling belongs to
  several dictionary rows, so the row reported can differ).

The old Azerbaijani miner was measured at about 80–86% precision on hand-checked samples
(turkic-idioms METHODS.md §2); the library keeps its correct hits and removes a few percent
of hits that were false, so its precision is higher by about that much. A 300-hit sample
per language checked by a native speaker is the next measurement (`eval-sample`, §6).

## 3. Voice: causatives are usually another idiom

`voice="same"` (default) refuses causative forms of the dictionary verb; `voice="any"`
allows them. Passives are always allowed. (`benchmarks/compare_options.py --b voice=same`)

| | Hits removed by "same" | Judged (sample) | PARSEME recall |
|---|---|---|---|
| Turkish | 118 of 6,789 (1.7%) | nearly all another expression | −0.7 points |
| Azerbaijani | 69 of 5,278 (1.3%) | nearly all another expression | — |
| Uzbek | 37 of 4,009 (0.9%) | nearly all another expression | — |

Removed, e.g.: *fark ettirmeden* (fark etmek), *doyuma ulaştırabilecek*, *aradan qaldırmaq*
(arada qalmaq), *başını qarışdırmaq* (başı qarışmaq), *gözlərini qamaşdırır*, *zardasini
qaynatib*. A first version also refused passives; that removed 8% of Turkish hits, mostly
correct ones (*dikkat edildiğinde*, *aday gösterilmemesi*, *bir daşla iki quş vurulur*), so
passives were allowed again. Limit: causatives in *-Ir/-Ar* (*geçir-*, *qaldır-* is caught,
*çıxar-*, *kaçır-*) look like the aorist and are left to the morphology check, which tags
them (`caus`); the golden files keep *ele geçmek* ~ *ele geçirdi* as a known error.

## 3b. Gap inside two-word expressions

A two-word idiom with one stray word between its words is mostly not the idiom (*at gibi* in
"At olabileceği **gibi** bir ayı", *göz kesilmek* in "göz ağrınızın kesildiğini"). Of 25
random Turkish web hits with a gap of one word, about 20 were wrong; the 25 with a gap of two
were all wrong. `Finder(two_word_gap=...)` sets the gap for two-word expressions only
(2026-12-02, PARSEME-TR, 2,500 uses of two-word idioms, strict):

| two-word gap | recall, two-word idioms | recall, all |
|---|---|---|
| 1 (library default) | 95.9% | 96.0% |
| 0 | 93.9% | 94.0% |

The default stays 1 (recall); turkic-idioms mines with 0 (precision: plenty of text, and
false sentences become training items).

## 4. Turkish without a headword list

Without `lexicon=`, inflected dictionary words (*gözüne*) are split by a suffix heuristic.
On PARSEME the recall is the same (95.6% vs 95.7% strict). On web text it finds 6.7% fewer
hits (6,225 vs 6,671 on 3,000 sentences); the lost ones are mostly weak gapped matches
(*için … yerleştireceği*, *ne … ki*), and it adds a few errors (*sağ olun* for *sakin olmak*).
So the TDK list helps a little but is not needed; the library works without it.

## 5. The optional Apertium verifier

`ApertiumVerifier` checks candidates with Apertium morphology (through TurkicNLP).

| | Hits | Confirmed | Rejected | No verdict | Rejections correct (30 sampled) |
|---|---|---|---|---|---|
| Turkish | 6,727 | 6,399 | 314 (4.7%) | 14 | ~22 |
| Azerbaijani | 5,278 | 3,109 | 220 (4.2%) | 1,949 | ~13 |
| Uzbek | 3,972 | 2,504 | 44 (1.1%) | 1,424 | ~22 |

- **Turkish, Uzbek:** useful opt-ins when precision matters more than recall.
- **Azerbaijani:** not recommended: the analyser misses common forms (*gəlir*, *atdı*,
  *gözünə*) and lacks verb readings for others (*ala*, *boğa*).
- What made it usable (each found by reading rejections): analysers keep voice, negation and
  ability in tags (`tut<pass>`, `getir<abil><neg>`); the Azerbaijani analyser writes *ayak* for
  *ayaq*; Turkish circumflex letters must be plain; the Uzbek analyser writes ʻ in lemmas
  (*koʻz*), the rules write ' (this one fix took Uzbek from 594 rejections, nearly all
  wrong, to 44).

## 6. How to measure again

```bash
# agreement with turkic-idioms, recall on PARSEME, option comparisons
# (need ../turkic-idioms with its data)
../turkic-idioms/.venv/bin/python benchmarks/parity.py --lang az --n 3000
.venv/bin/python benchmarks/recall_parseme.py same            # or: any, --no-lexicon
.venv/bin/python benchmarks/compare_options.py --lang tr --b voice=same

# precision by hand (the measurement still to do with native speakers)
turkic-mwe eval-sample --lang az --expressions idioms.txt corpus.txt -n 300 -o check.csv
# fill the 'correct' column with y / n / ?
turkic-mwe eval-score check.csv      # precision with a 95% Wilson interval
```
