"""Dictionary notation -> the spellings it stands for.

Dictionaries pack several forms into one headword:

    alternative   "aba altından sopa (veya değnek) göstermek"   or-words: veya, yoki, yaxud
                  "burnining ustida (uchida)"                    bare word in parentheses
                  "bad olmoq/ bad yemoq", "senda/siz"            slash
    optional      "(birine) gün doğmak", "... (olmak)"           optional word
    in-word       "ol(ma)maq" = olmaq / olmamaq, "adab(i)ni"    optional letters
    slot          "birinin ... çalmak"                           any word(s) go here

`expand()` returns every plain form; `Language.forms()` adds the language's own steps and
keys. Ported from turkic-idioms (text/variants.py), where it merges dictionary entries.
"""

from __future__ import annotations

import itertools
import re

MAX_FORMS = 256  # forms kept per expression
MAX_COMBINATIONS = 4096  # optional/alternative groups tried per expression
SLOT = "…"  # canonical slot marker inside forms
_PAREN = re.compile(r"\(([^()]*)\)")
_WS = re.compile(r"\s+")
_INWORD_PAREN = re.compile(r"(?<=\w)\(([^()\s]*)\)(?=\w)")  # letters inside a word only

Choice = tuple[str, str, int, bool] | tuple[str, str] | None


def _options(inner: str, or_words: tuple[str, ...]) -> tuple[list[str], bool]:
    """'(veya a veya b)' -> (['a', 'b'], True); '(olmak)' -> (['olmak'], False)."""
    text = inner.strip()
    if or_words:
        ors = "|".join(map(re.escape, or_words))
        head = rf"^(?:{ors})\s+"
        if re.match(head, text):
            text = re.sub(head, "", text)
            alts = re.split(rf"\s+(?:{ors})\s+", text)
            return [a.strip() for a in alts if a.strip()], True
    return ([text] if text and text not in ("...", SLOT) else []), False


def _expand_parens(expr: str, or_words: tuple[str, ...]) -> tuple[set[str], bool]:
    """Each '(...)' group either replaces the word(s) before it or is optional.
    Returns the forms and whether the combination limit cut some of them."""
    parts = _PAREN.split(expr)
    texts, inners = parts[0::2], parts[1::2]
    if not inners:
        return {expr}, False
    choices: list[list[Choice]] = []
    for inner in inners:
        alts, explicit_or = _options(inner, or_words)
        opts: list[Choice] = [None]
        for alt in alts:
            opts.extend(("repl", alt, n, explicit_or) for n in sorted({1, len(alt.split())}))
            if not explicit_or:
                opts.append(("ins", alt))
        choices.append(opts)
    total = 1
    for opts in choices:
        total *= len(opts)
    forms: set[str] = set()
    for combo in itertools.islice(itertools.product(*choices), MAX_COMBINATIONS):
        out = texts[0]
        for choice, nxt in zip(combo, texts[1:], strict=True):
            if choice is not None and choice[0] == "repl":
                words = out.rstrip().split(" ")
                n, explicit = choice[2], choice[3]  # type: ignore[misc]
                # '(veya x)' may replace the whole word before it ('kafa (veya baş) tutmak');
                # a bare '(x)' never replaces everything before it
                if out.strip() and (len(words) > n or (explicit and len(words) >= n)):
                    out = " ".join([*words[:-n], choice[1]]) + " "
            elif choice is not None:
                out = out.rstrip() + " " + choice[1] + " "
            out += nxt
        forms.add(_WS.sub(" ", out).strip())
    return forms, total > MAX_COMBINATIONS


_SLASH_RUN = re.compile(r"[^\s/]+(?:\s*/\s*[^\s/]+)+")


def _expand_slash(expr: str) -> set[str]:
    """'bad olmoq/ bad yemoq' -> both phrases; 'su/ ateş/ toprak olmak' -> three forms."""
    if "/" not in expr:
        return {expr}
    phrases = [p.strip() for p in expr.split("/") if p.strip()]
    if len(phrases) > 1 and all(len(p.split()) >= 2 for p in phrases):
        return set(phrases)
    forms, done = {expr}, set()
    while forms:
        f = forms.pop()
        m = _SLASH_RUN.search(f)
        if not m:
            done.add(f)
            continue
        options = [o.strip() for o in m.group().split("/") if o.strip()]
        forms |= {f[: m.start()] + o + f[m.end() :] for o in options}
        if len(forms) + len(done) > MAX_FORMS:
            break
    return done | {f for f in forms if "/" not in f}


def inword_optional(text: str, keep: bool) -> str:
    """'ol(ma)maq' -> 'olmaq' (keep=False) / 'olmamaq' (keep=True)."""
    return _INWORD_PAREN.sub(lambda m: m.group(1) if keep else "", text)


def mark_slots(text: str) -> str:
    """'...', '…', '(...)' -> one slot marker word."""
    text = re.sub(r"\(\s*(?:\.\.\.|…)\s*\)", f" {SLOT} ", text)
    return _WS.sub(" ", text.replace("...", f" {SLOT} ").replace("…", f" {SLOT} ")).strip()


def expand_checked(expr: str, or_words: tuple[str, ...]) -> tuple[set[str], bool]:
    """Every plain form a headword stands for (with in-word optional letters both ways) and
    whether a limit (MAX_COMBINATIONS, MAX_FORMS) cut some of them. Forms keep the slot
    marker; a lone word left by an expansion is dropped."""
    expr = mark_slots(expr)
    forms: set[str] = set()
    truncated = False
    for base in {inword_optional(expr, False), inword_optional(expr, True)}:
        for f in _expand_slash(base):
            more, cut = _expand_parens(f, or_words)
            forms |= more
            truncated = truncated or cut
    if len(forms) > MAX_FORMS:
        forms, truncated = set(sorted(forms)[:MAX_FORMS]), True
    return {f for f in forms if len([w for w in f.split() if w != SLOT]) >= 2}, truncated


def expand(expr: str, or_words: tuple[str, ...]) -> set[str]:
    """`expand_checked` without the truncation flag."""
    return expand_checked(expr, or_words)[0]
