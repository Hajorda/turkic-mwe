# turkic-mwe

Find idioms, proverbs and set phrases in running Turkic text, in any inflected form.

```python
from turkic_mwe import Finder

finder = Finder("az", ["göz atmaq", "ürəyi yarpaq kimi əsmək"])
for hit in finder.find("Səhər o, qəzetlərə tələsik göz atdı. Onun ürəyi yarpaq kimi əsirdi."):
    print(hit.matched, hit.spans)
# göz atdı [(27, 30), (31, 35)]
# ürəyi yarpaq kimi əsirdi [(42, 47), (48, 54), (55, 59), (60, 66)]
```

In Turkic languages one idiom appears in dozens of forms (*göz atmaq* → *göz atdı*,
*gözünü atıb*; *ağız açmak* → *ağzını açtı*). Plain search misses them; prefix search finds
wrong ones (*gəlmək* in *gəlinlik*). This library knows each language's endings and
sound changes, so it finds the real forms and only those.

**Languages:** Turkish (`tr`), Azerbaijani (`az`), Uzbek (`uz`). Kazakh and Uyghur are planned.
**Status:** alpha (0.1.0.dev). API may still change. Measured quality: [docs/quality.md](docs/quality.md)
(Turkish recall on hand-annotated PARSEME idioms: 95.7%; native-speaker precision checks pending).

## Install

```bash
pip install turkic-mwe                 # pure Python, no dependencies
pip install "turkic-mwe[apertium]"     # + optional morphology check (Linux, macOS)
```

(Not on PyPI yet: install from a clone with `pip install .`)

## What it handles

| | Example |
|---|---|
| Inflection, person, case | *ağız açmak* ~ *ağzını açıp*; *göz atmaq* ~ *göz atdım* |
| Sound changes | softening *ayaq* ~ *ayağı*, *kitap* ~ *kitabı*; vowel drop *burun* ~ *burnu* |
| Words in between | *etekleri zil çalmak* ~ *Etekleri adeta zil çalıyordu* (shown as `Etekleri … zil çalıyordu`) |
| Look-alikes kept out | *göz* ≠ *gözlük*; *at-* ≠ *ateş*, *atlet*; *gəl-* ≠ *gəlinlik*; *ye-* ≠ *yerə* |
| Case agreement (tr) | *ortada olmak* needs *ortada*, not *orta* |
| Voice | causatives are another idiom and are refused by default (*taş atmak* ≠ *taş attırdı*; `voice="any"` allows them); passives match (*dikkat edildi*) |
| Dictionary notation | `göz (veya gözünü) dikmek`, `ol(ma)maq`, `birinin ... çalmak`, `bad olmoq/ bad yemoq` |
| Placeholders | *birinin kapısını çalmak* finds *Komşunun kapısını çaldık* |
| Spelling and script | Turkic İ/ı; ǝ/ä for ə; Cyrillic look-alikes in Latin words; Uzbek ʻ ʼ ’ ‘ ' \` all the same; Cyrillic Uzbek and Azerbaijani input (spans still point into your text) |
| Sentences | matches never cross a sentence boundary |

## The `Hit`

| Field | |
|---|---|
| `expression`, `form` | what you passed, and the spelling that matched |
| `spans` | one `(start, end)` per expression word, into **your** text |
| `matched`, `sentence`, `sentence_span` | the words found (`…` for skipped words) and their sentence |
| `gap_words`, `score` | words in between; an ordering score (1.0 = adjacent; not a probability) |
| `why` | the rule that accepted each word, e.g. `("verb stem 'at' + verb ending", "atdı")` |
| `verified` | second-stage verdict: `True` / `False` / `None` (not run or no verdict) |

`finder.explain("göz atmaq", "gözlədi")` shows why a token is or is not a form of each word;
`finder.skipped` lists expressions that could not be used, with the reason.

## Turkish needs a word list

Turkish dictionary entries are often inflected (*gözüne*, *ağzını*). To match other persons
(*gözüme*, *ağzımı*) the root is found in a headword list. **No list is bundled** (the best
one, TDK's, is copyrighted). Pass one (one word per line) or set an environment variable:

```python
Finder("tr", idioms, lexicon="headwords.txt")
```
```bash
export TURKIC_MWE_TR_LEXICON=/path/to/headwords.txt
```

Without it a suffix heuristic is used, and a warning says so. Measured: recall on PARSEME is
the same either way (95.6% vs 95.7%); on web text the list finds ~7% more hits.

## Command line

```bash
turkic-mwe find --lang az --expressions idioms.txt corpus.txt          # one text per line
turkic-mwe find --lang az -e "göz atmaq" --jsonl corpus.txt > hits.jsonl
turkic-mwe explain --lang az -e "göz atmaq" gözlədi
turkic-mwe eval-sample --lang az --expressions idioms.txt corpus.txt -n 300 -o check.csv
turkic-mwe eval-score check.csv        # precision with a 95% Wilson interval
```

## Optional: morphology check

```python
from turkic_mwe.verify import ApertiumVerifier

verifier = ApertiumVerifier.download(["tr"])  # Apertium analysers via TurkicNLP, once
finder = Finder("tr", idioms, lexicon="headwords.txt", verifier=verifier)
```

Rejected hits get `verified=False` and a low score; nothing is removed, so you decide. On
Turkish and Uzbek about 22 of 30 sampled rejections were right; on Azerbaijani the analyser
is too small to help (numbers: [docs/quality.md](docs/quality.md)).
The analysers are GPL-3.0 and are downloaded separately; this library does not include them.

## Measuring quality on your data

Precision depends on your text. `eval-sample` draws random hits (at most one per expression)
into a CSV; mark each `y`/`n`/`?`; `eval-score` gives precision with a 95% confidence
interval. Every language here was measured this way and against the miners it replaces.

## Development

```bash
uv sync --group dev
uv run pytest            # tests, incl. golden sentences per language
uv run ruff check && uv run mypy
```

Adding a language: [CONTRIBUTING.md](CONTRIBUTING.md). Design and roadmap: [docs/PLAN.md](docs/PLAN.md).

## Licence

Apache-2.0 ([LICENSE](LICENSE), [NOTICE](NOTICE)). The optional Apertium analysers are
GPL-3.0 and are downloaded separately by TurkicNLP; they are not part of this package.

Grew out of the matchers in [turkic-idioms](https://github.com/Hajorda/turkic-idioms)
(SIGTURK 2027 shared task, Idioms and Conventional Expressions), which mined about 480,000
example sentences with them.
