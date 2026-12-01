"""The public API: Finder, Hit, explain, slots, placeholders, verifier, evaluation, CLI."""

from __future__ import annotations

import json

import pytest

from turkic_mwe import Finder, Hit, load_expressions
from turkic_mwe.cli import main
from turkic_mwe.evaluation import sample, score, wilson, write_sheet

from .conftest import TR_LEXICON

SENT = "Səhər o, qəzetlərə tələsik göz atdı. Axşam da göz atdı."


def test_find_returns_ordered_hits_with_spans():
    hits = Finder("az", ["göz atmaq"]).find(SENT)
    assert [h.matched for h in hits] == ["göz atdı", "göz atdı"]
    h = hits[0]
    assert isinstance(h, Hit) and SENT[h.start : h.end] == "göz atdı"
    assert h.sentence == "Səhər o, qəzetlərə tələsik göz atdı." and h.gap_words == 0
    assert h.score == 1.0 and len(h.why) == 2 and h.verified is None
    assert json.loads(json.dumps(h.to_dict()))["spans"] == [[27, 30], [31, 35]]


def test_gap_lowers_the_score_and_shows_as_ellipsis():
    (h,) = Finder("tr", ["etekleri zil çalmak"], lexicon=TR_LEXICON).find(
        "Etekleri adeta zil çalıyordu."
    )
    assert h.matched == "Etekleri … zil çalıyordu" and h.gap_words == 1 and h.score < 1


def test_max_gap_and_validation():
    f = Finder("tr", ["etekleri zil çalmak"], lexicon=TR_LEXICON, max_gap=0)
    assert f.find("Etekleri adeta zil çalıyordu.") == []
    with pytest.raises(ValueError, match="max_gap"):
        Finder("az", ["göz atmaq"], max_gap=-1)
    with pytest.raises(ValueError, match="unsupported"):
        Finder("xx", ["a b"])


def test_slot_allows_a_longer_gap():
    f = Finder("tr", ["... (ile) ağız tadıyla"], lexicon=TR_LEXICON)
    assert f.patterns  # notation parsed; '...' at the edge disappears
    g = Finder("tr", ["ağız ... açmak"], lexicon=TR_LEXICON)
    assert g.patterns[0].gaps == (4,)
    assert g.find("Ağzını hiç kimseye karşı açmadı.")[0].gap_words == 3


def test_skipped_and_explain():
    f = Finder("az", ["göz atmaq", "bir göz", "tək"])
    assert f.skipped == {"bir göz": "only function words", "tək": "one word"}
    assert "no " in f.explain("göz atmaq", "gözlədi")
    assert "only function words" in f.explain("bir göz", "x")
    assert "Finder('az', 1 expressions" in repr(f)


def test_find_iter_streams():
    got = list(Finder("az", ["göz atmaq"]).find_iter(["yox", SENT]))
    assert [i for i, _ in got] == [1, 1]


def test_verifier_changes_score_and_flag():
    class No:
        def verify(self, lang, hit, words):
            assert [t for _, t in words] == ["göz", "atdı"]
            return False

    (h, _) = Finder("az", ["göz atmaq"], verifier=No()).find(SENT)
    assert h.verified is False and h.score <= 0.2


def test_evaluation_roundtrip(tmp_path):
    hits = Finder("az", ["göz atmaq"]).find(SENT)
    rows = sample(hits, n=5, per_expression=2)
    assert rows[0]["sentence"].count("[") == 2
    for r, mark in zip(rows, ["y", "n"], strict=True):
        r["correct"] = mark
    result = score(write_sheet(rows, tmp_path / "s.csv"))
    assert result["judged"] == 2 and result["precision"] == 0.5
    lo, hi = wilson(95, 100)
    assert 0.88 < lo < 0.9 and 0.97 < hi < 0.99


def test_load_expressions(tmp_path):
    (tmp_path / "a.txt").write_text("# comment\ngöz atmaq\n\nürəyi əsmək\n", "utf-8")
    (tmp_path / "a.jsonl").write_text('{"expression": "göz atmaq"}\n', "utf-8")
    (tmp_path / "a.csv").write_text("expression,x\ngöz atmaq,1\n", "utf-8")
    assert load_expressions(str(tmp_path / "a.txt")) == ["göz atmaq", "ürəyi əsmək"]
    assert load_expressions(str(tmp_path / "a.jsonl")) == ["göz atmaq"]
    assert load_expressions(str(tmp_path / "a.csv")) == ["göz atmaq"]


def test_cli(tmp_path, capsys):
    corpus = tmp_path / "c.txt"
    corpus.write_text(SENT + "\nheç nə\n", "utf-8")
    main(["find", "--lang", "az", "-e", "göz atmaq", "--jsonl", str(corpus)])
    lines = [json.loads(x) for x in capsys.readouterr().out.splitlines()]
    assert len(lines) == 2 and lines[0]["line"] == 1
    main(["explain", "--lang", "az", "-e", "göz atmaq", "gözünə"])
    assert "yes" in capsys.readouterr().out
    out = tmp_path / "check.csv"
    main(["eval-sample", "--lang", "az", "-e", "göz atmaq", str(corpus), "-o", str(out)])
    assert out.exists()
    main(["eval-score", str(out)])
    assert '"judged": 0' in capsys.readouterr().out
    main(["languages"])
    assert "az\tAzerbaijani" in capsys.readouterr().out


def test_tiny_words_become_gaps_instead_of_refusing_the_proverb():
    f = Finder("tr", ["an beni bir kozla o da çürük çıksın"], lexicon=TR_LEXICON)
    assert not f.skipped and "o" not in f.patterns[0].form.split()
    (h,) = f.find("An beni bir kozla, o da çürük çıksın.")
    assert h.matched.endswith("çıksın")


def test_only_a_leading_placeholder_is_dropped():
    f = Finder("tr", ["birinin kapısını çalmak", "dünya birinin olmak"], lexicon=TR_LEXICON)
    forms = {p.expression: p.form for p in f.patterns}
    assert forms["birinin kapısını çalmak"] == "kapısını çalmak"
    assert forms["dünya birinin olmak"] == "dünya birinin olmak"  # stays literal
    assert f.find("Alman, hakkıyla Dünya Şampiyonu olduğuna kaniydim.") == []


def test_tiny_word_in_a_short_expression_is_refused():
    f = Finder("tr", ["bir o kadar"], lexicon=TR_LEXICON)
    assert f.skipped == {"bir o kadar": "a tiny word left out leaves too little"}


def test_voice_same_refuses_causatives_but_not_passives():
    text = "Taşı attırdı. Çocuklar taş attılar. Konuya dikkat edildi."
    exprs = ["taş atmak", "dikkat etmek"]
    same = Finder("tr", exprs, lexicon=TR_LEXICON)  # default voice="same"
    assert [h.matched for h in same.find(text)] == ["taş attılar", "dikkat edildi"]
    anyv = Finder("tr", exprs, lexicon=TR_LEXICON, voice="any")
    assert [h.matched for h in anyv.find(text)] == ["Taşı attırdı", "taş attılar", "dikkat edildi"]
    assert "same voice" in same.explain("taş atmak", "attırdı")
    with pytest.raises(ValueError, match="voice"):
        Finder("tr", exprs, lexicon=TR_LEXICON, voice="other")


def test_cli_voice_option(tmp_path, capsys):
    corpus = tmp_path / "c.txt"
    corpus.write_text("Taşı attırdı.\n", "utf-8")
    main(["find", "--lang", "tr", "-e", "taş atmak", "--lexicon", str(TR_LEXICON), str(corpus)])
    assert capsys.readouterr().out == ""
    main(
        [
            "find",
            "--lang",
            "tr",
            "-e",
            "taş atmak",
            "--lexicon",
            str(TR_LEXICON),
            "--voice",
            "any",
            str(corpus),
        ]
    )
    assert "attırdı" in capsys.readouterr().out
