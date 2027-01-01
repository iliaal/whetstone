"""Batch evaluation must preserve the sequential trigger matcher."""

import random
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import distiller


def matched(queries, pattern, negative=""):
    report = distiller.eval_triggers("test", queries, pattern=pattern, negative=negative)
    return [entry["matched"] for entry in report["matches"]]


def record_grep(monkeypatch):
    calls = []
    original = subprocess.run

    def run(args, *rest, **kwargs):
        calls.append(args[1])
        return original(args, *rest, **kwargs)

    monkeypatch.setattr(distiller.subprocess, "run", run)
    return calls


@pytest.mark.parametrize("sequence", [list, tuple])
def test_multiple_queries_share_grep_processes(monkeypatch, sequence):
    calls = record_grep(monkeypatch)
    positive = sequence([
        "unrelated\nsecond line",
        "first\nalpha",
        "alpha\nthird\nfourth",
        "",
        "skip this: alpha",
        "before\nalpha skip",
        "alpha",
        "7:alpha\n8:alpha",
        "tail",
    ])
    negative = sequence(["alpha\nlast", "none", "", "skip"])
    expected = [False, True, True, False, False, False, True, True, False,
                True, False, False, False]
    assert matched({"should_trigger": positive, "should_not_trigger": negative},
                   "alpha", "skip") == expected
    assert calls == ["-nE", "-nE"]


@pytest.mark.parametrize("pattern,negative,queries", [
    ("", "", ["", "text", "a\nb"]),
    ("^$", "", ["", "text", "a\n\nb", "\n\n"]),
    ("^first$", "^first$", ["first", "first\nsecond", "FIRST"]),
    ("-[[:alpha:]]+$", "", ["use -ABC", "use -123", "x\n-z"]),
    ("one\ntwo", "three", ["one", "two\nthree", "four"]),
    (r"[[:cntrl:]]", "", ["a\rb", "a\x01b", "plain"]),
    (r"\bphp\b", "", ["PHP", "phps", "php\x00", "php\u2028x"]),
    ("alpha", "[", ["one", "two", "three"]),
    ("nothing", "", ["alpha", "beta"]),
    ("alpha", "", ["only alpha", "only beta"]),
    ("^..$", "", ["é", "漢字", "ab", "🎉"]),
])
def test_batch_matches_sequential_ere(monkeypatch, pattern, negative, queries):
    monkeypatch.setenv("LC_ALL", "C.UTF-8")
    expected = [distiller._trigger_fires(pattern, negative, query) for query in queries]
    calls = record_grep(monkeypatch)
    result = matched({"should_trigger": queries[:1], "should_not_trigger": queries[1:]},
                     pattern, negative)
    assert result == expected
    assert calls[0] == "-nE"
    assert all(call == "-nE" for call in calls)


def test_seeded_differential_against_sequential_matcher():
    rng = random.Random(174)
    fragments = ["", "alpha", "beta", "skip", "3:4", "é", "\r", "\x00", "ALPHA", " "]
    patterns = ["alpha", "^beta$", "alpha|beta", "^$", "(alpha|beta) skip",
                r"[[:digit:]]+:", "", "skip\nalpha"]
    seen = set()
    for _ in range(60):
        queries = []
        for _ in range(rng.randrange(2, 9)):
            queries.append(rng.choice(["", " ", "\n"]).join(
                rng.choice(fragments) for _ in range(rng.randrange(1, 5))))
        pattern = rng.choice(patterns)
        negative = rng.choice(["", "skip", "^beta$", "alpha"])
        split = rng.randrange(len(queries) + 1)
        expected = [distiller._trigger_fires(pattern, negative, query) for query in queries]
        actual = matched({"should_trigger": queries[:split],
                          "should_not_trigger": queries[split:]}, pattern, negative)
        assert actual == expected
        seen.update(actual)
    assert seen == {False, True}


@pytest.mark.parametrize("pattern,negative,queries,message", [
    ("[", "", {"should_trigger": ["a", "b"]}, "trigger matcher exited 2: grep: Invalid regular expression"),
    ("[", "skip", {"should_trigger": ["a", "b"]}, "trigger matcher exited 2: grep: Invalid regular expression"),
    ("a", "[", {"should_trigger": ["a"], "should_not_trigger": ["a", "b"]},
     "trigger matcher exited 2: grep: Invalid regular expression"),
])
def test_batch_grep_errors_report_original_error(capsys, pattern, negative, queries, message):
    with pytest.raises(SystemExit) as exc:
        distiller.eval_triggers("test", queries, pattern=pattern, negative=negative)
    assert exc.value.code == 2
    assert capsys.readouterr().err == f"Error: {message}\n"


@pytest.mark.parametrize("code", [2, 3, 127, -9])
@pytest.mark.parametrize("failing_pattern", [b"alpha", b"skip"], ids=["positive", "suppression"])
def test_batch_failure_codes_fall_back_to_sequential(monkeypatch, code, failing_pattern):
    calls = []
    original = subprocess.run

    def run(args, *rest, **kwargs):
        calls.append((args[1], args[3]))
        if args[1] == "-nE" and args[3] == failing_pattern:
            return subprocess.CompletedProcess(args, code, stdout=b"", stderr=b"transient failure")
        return original(args, *rest, **kwargs)

    monkeypatch.setattr(distiller.subprocess, "run", run)
    queries = {"should_trigger": ["alpha", "none"], "should_not_trigger": ["alpha skip", "alpha again"]}
    report = distiller.eval_triggers("test", queries, pattern="alpha", negative="skip")
    assert [entry["matched"] for entry in report["matches"]] == [True, False, False, True]
    expected = [("-nE", b"alpha")]
    if failing_pattern == b"skip":
        expected.append(("-nE", b"skip"))
    expected += [
        ("-qE", b"alpha"), ("-qE", b"skip"),
        ("-qE", b"alpha"),
        ("-qE", b"alpha"), ("-qE", b"skip"),
        ("-qE", b"alpha"), ("-qE", b"skip"),
    ]
    assert calls == expected


def test_missing_grep_reports_original_error(monkeypatch, capsys):
    monkeypatch.setenv("PATH", "")
    with pytest.raises(SystemExit) as exc:
        distiller.eval_triggers("test", {"should_trigger": ["a", "b"]}, pattern="a", negative="")
    assert exc.value.code == 2
    error = capsys.readouterr().err
    assert error.startswith("Error: cannot run trigger matcher:")
    assert error.count("Error:") == 1


@pytest.mark.parametrize("bad,exception", [(42, AttributeError), ("\ud800", UnicodeEncodeError)])
@pytest.mark.parametrize("where", ["should_trigger", "should_not_trigger"])
def test_malformed_query_raises_same_exception(bad, exception, where):
    queries = {"should_trigger": ["alpha", "beta"], "should_not_trigger": ["alpha"]}
    queries[where].insert(0, bad)
    with pytest.raises(exception):
        distiller.eval_triggers("test", queries, pattern="alpha", negative="")


@pytest.mark.parametrize("bad", [42, "\ud800"])
def test_earlier_grep_error_precedes_later_malformed_query(capsys, bad):
    with pytest.raises(SystemExit) as exc:
        distiller.eval_triggers("test", {"should_trigger": ["a", "b", bad]},
                                pattern="[", negative="")
    assert exc.value.code == 2
    assert "Invalid regular expression" in capsys.readouterr().err


@pytest.mark.parametrize("pattern", [b"a", "a\x00b", "\ud800"])
def test_malformed_patterns_raise_as_sequential(pattern):
    with pytest.raises((AttributeError, ValueError)) as single:
        distiller._trigger_fires(pattern, "", "a")
    with pytest.raises(type(single.value)) as multiple:
        distiller.eval_triggers("test", {"should_trigger": ["a", "b"]},
                                pattern=pattern, negative="")
    assert str(multiple.value) == str(single.value)


def test_generator_and_string_query_collections():
    queries = {"should_trigger": (q for q in ["a", "bc", "ax"]), "should_not_trigger": "bax"}
    report = distiller.eval_triggers("test", queries, pattern="^a$", negative="")
    assert [(m["query"], m["matched"]) for m in report["matches"]] == [
        ("a", True), ("bc", False), ("ax", False), ("b", False), ("a", True), ("x", False)]

    report = distiller.eval_triggers(
        "test", {"should_trigger": "aba", "should_not_trigger": []},
        pattern="^a$", negative="")
    assert [m["matched"] for m in report["matches"]] == [True, False, True]


@pytest.mark.parametrize("queries,pattern,expected_calls", [
    ({}, "[", []),
    ({"should_trigger": ["alpha"]}, "alpha", ["-qE"]),
    ({"should_not_trigger": ["alpha"]}, "alpha", ["-qE"]),
])
def test_zero_or_one_query_keeps_sequential_matching(monkeypatch, queries, pattern, expected_calls):
    calls = record_grep(monkeypatch)
    distiller.eval_triggers("test", queries, pattern=pattern, negative="")
    assert calls == expected_calls


def test_matching_uses_c_locale_bytes(monkeypatch):
    monkeypatch.setenv("LC_ALL", "C.UTF-8")
    # é is two UTF-8 bytes; each dot matches one byte in the C locale.
    assert matched({"should_trigger": ["é"], "should_not_trigger": ["a"]}, "^..$") == [True, False]
    assert matched({"should_trigger": ["é"]}, "^..$") == [True]
