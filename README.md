# turkic-mwe

Find idioms, proverbs and set phrases in running Turkic text, in any inflected form.

> **Status: planning.** Nothing to install yet. The plan, design and milestones are in
> [docs/PLAN.md](docs/PLAN.md).

```python
from turkic_mwe import Finder

finder = Finder("az", ["göz atmaq"])
finder.find("Səhər o, qəzetlərə tələsik göz atdı.")
# [Hit(expression='göz atmaq', spans=[(27, 30), (31, 35)], ...)]
```

- **Languages planned for 0.1:** Turkish, Azerbaijani, Uzbek (Kazakh and Uyghur later).
- **Measured, not claimed:** each language ships with its precision on a hand-checked sample
  and the tools to measure it again.
- **Two stages:** fast rules find candidates; an optional morphology check (Apertium via
  [TurkicNLP](https://pypi.org/project/turkicnlp/)) confirms them.

Grew out of the matchers in [turkic-idioms](https://github.com/Hajorda/turkic-idioms)
(SIGTURK 2027 shared task, Idioms and Conventional Expressions).
