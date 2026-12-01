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

MAX_FORMS = 32
SLOT = "…"  # canonical slot marker inside forms
_PAREN = re.compile(r"\(([^()]*)\)")
_WS = re.compile(r"\s+")
_INWORD_PAREN = re.compile(r"(?<=\w)\(([^()\s]*)\)(?=\w)")  # letters inside a word only

Choice = tuple[str, str, int] | tuple[str, str] | None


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


def _expand_parens(expr: str, or_words: tuple[str, ...]) -> set[str]:
    """Each '(...)' group either replaces the word(s) before it or is optional."""
    parts = _PAREN.split(expr)
    texts, inners = parts[0::2], parts[1::2]
    if not inners:
        return {expr}
    choices: list[list[Choice]] = []
    for inner in inners:
        alts, explicit_or = _options(inner, or_words)
        opts: list[Choice] = [None]
        for alt in alts:
            opts.extend(("repl", alt, n) for n in sorted({1, len(alt.split())}))
            if not explicit_or:
                opts.append(("ins", alt))
        choices.append(opts)
    forms: set[str] = set()
    for combo in itertools.islice(itertools.product(*choices), MAX_FORMS * 4):
        out = texts[0]
        for choice, nxt in zip(combo, texts[1:], strict=True):
            if choice is not None and choice[0] == "repl":
                words = out.rstrip().split(" ")
                n = choice[2]  # type: ignore[misc]
                if len(words) > n:  # never replace the whole prefix away
                    out = " ".join([*words[:-n], choice[1]]) + " "
            elif choice is not None:
                out = out.rstrip() + " " + choice[1] + " "
            out += nxt
        forms.add(_WS.sub(" ", out).strip())
        if len(forms) >= MAX_FORMS:
            break
    return forms


def _expand_slash(expr: str) -> set[str]:
    if "/" not in expr:
        return {expr}
    phrases = [p.strip() for p in expr.split("/") if p.strip()]
    if len(phrases) > 1 and all(len(p.split()) >= 2 for p in phrases):
        return set(phrases)
    m = re.search(r"(\S+)\s*/\s*(\S+)", expr)
    if not m:
        return {expr}
    return {expr[: m.start()] + w + expr[m.end() :] for w in (m.group(1), m.group(2))}


def inword_optional(text: str, keep: bool) -> str:
    """'ol(ma)maq' -> 'olmaq' (keep=False) / 'olmamaq' (keep=True)."""
    return _INWORD_PAREN.sub(lambda m: m.group(1) if keep else "", text)


def mark_slots(text: str) -> str:
    """'...', '…', '(...)' -> one slot marker word."""
    text = re.sub(r"\(\s*(?:\.\.\.|…)\s*\)", f" {SLOT} ", text)
    return _WS.sub(" ", text.replace("...", f" {SLOT} ").replace("…", f" {SLOT} ")).strip()


def expand(expr: str, or_words: tuple[str, ...]) -> set[str]:
    """Every plain form a headword stands for (with in-word optional letters both ways).
    Forms keep the slot marker; a lone word left by an expansion is dropped."""
    expr = mark_slots(expr)
    forms: set[str] = set()
    for base in {inword_optional(expr, False), inword_optional(expr, True)}:
        for f in _expand_slash(base):
            forms |= _expand_parens(f, or_words)
            if len(forms) >= MAX_FORMS:
                break
    return {f for f in forms if len([w for w in f.split() if w != SLOT]) >= 2}
