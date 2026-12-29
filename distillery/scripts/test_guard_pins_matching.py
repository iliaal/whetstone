"""Exercise the guard-pins CLI's zero-, one- and multi-fragment matching."""
import importlib.util
from pathlib import Path
import random
import re
import subprocess
import sys

import pytest


SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "plugins/whetstone/skills/ia-writing-tests/scripts/guard_pins.py"
)


@pytest.fixture
def small_corpus(tmp_path):
    (tmp_path / "app.py").write_text(
        'raise ValueError(f"{long_placeholder_identifier}")\n'
        'raise ValueError(f"{not_asserted_placeholder}")\n'
        'raise ValueError(f"  shipment account is locked {reason}  ")\n'
        'raise ValueError(f"  inventory location is missing {reason}  ")\n'
        'raise ValueError("invalid warehouse destination")\n'
        'raise ValueError("unknown warehouse destination")\n',
        encoding="utf-8",
    )
    (tmp_path / "test_app.py").write_text(
        'assert "long_placeholder_identifier" in str(error)\n'
        'assert "shipment account is locked because of a hold" in str(error)\n'
        'assert "invalid warehouse" in str(error)\n'
        'assert "unrelated order failure" in str(error)\n',
        encoding="utf-8",
    )
    return tmp_path


def assert_small_report(out):
    assert "6 distinct guard literals in 1 source files; 3 contain" in out
    assert out.split("== first 60 unpinned\n", 1)[1].splitlines() == [
        "app.py:2  {not_asserted_placeholder}",
        "app.py:4    inventory location is missing {reason}  ",
        "app.py:6  unknown warehouse destination",
    ]


def test_guard_pins_zero_and_single_fragment_matches(small_corpus):
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--src", "app.py", "--tests", "test_app.py"],
        cwd=small_corpus, capture_output=True, text=True, timeout=20,
    )
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert_small_report(result.stdout)


def test_simple_guard_pins_do_not_call_multi_fragment_matcher(small_corpus, monkeypatch, capsys):
    spec = importlib.util.spec_from_file_location("guard_pins", SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    def unexpected_match(*args):
        pytest.fail("simple guard should not call the general ordered-fragment matcher")

    monkeypatch.setattr(mod, "contains_in_order", unexpected_match)
    monkeypatch.chdir(small_corpus)
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--src", "app.py", "--tests", "test_app.py"])
    assert mod.main() == 0
    report = capsys.readouterr()
    assert report.err == ""
    assert_small_report(report.out)


@pytest.mark.parametrize("needle_min", [0, -1])
def test_empty_fragment_retains_nonpositive_threshold_semantics(tmp_path, needle_min):
    (tmp_path / "app.py").write_text(
        'raise ValueError(f"{long_placeholder_identifier}")\n', encoding="utf-8"
    )
    (tmp_path / "test_app.py").write_text(
        'assert "unrelated message" in str(error)\n', encoding="utf-8"
    )
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--src", "app.py", "--tests", "test_app.py",
         "--needle-min", str(needle_min)],
        cwd=tmp_path, capture_output=True, text=True, timeout=20,
    )
    assert result.returncode == 0, result.stderr
    assert "1 distinct guard literals in 1 source files; 0 contain" in result.stdout


def run_in_process(tmp_path, monkeypatch, capsys, guards, needles, minimum, setup=None):
    (tmp_path / "app.py").write_text(
        "".join(f'raise ValueError("{guard}")\n' for guard in guards), encoding="utf-8"
    )
    (tmp_path / "test_app.py").write_text(
        "".join(f'assert "{needle}"\n' for needle in needles) or "# no needles\n",
        encoding="utf-8",
    )
    spec = importlib.util.spec_from_file_location("guard_pins", SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if setup is not None:
        setup(mod)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", [
        str(SCRIPT), "--src", "app.py", "--tests", "test_app.py",
        "--min-length", "1", "--needle-min", str(minimum), "--limit", "10000",
    ])
    assert mod.main() == 0
    report = capsys.readouterr()
    assert report.err == ""
    detail = report.out.split("== first 10000 unpinned\n", 1)[1]
    return [line.split("  ", 1)[1] for line in detail.splitlines()]


@pytest.mark.parametrize("minimum", [-1, 0, 1, 3, 12])
def test_guard_matching_agrees_with_pairwise_reference(tmp_path, monkeypatch, capsys, minimum):
    rng = random.Random(155)
    alphabet = "abc\x00é"
    for _ in range(12):
        def text(low=0, high=10 if minimum <= 3 else 24):
            return "".join(rng.choice(alphabet) for _ in range(rng.randint(low, high)))

        needles = sorted({text() for _ in range(rng.randint(0, 12))})
        guards = []
        for _ in range(20):
            guard = "{}".join(text(0, 8) for _ in range(rng.randint(1, 4)))
            if guard and guard not in guards:
                guards.append(guard)
        actual = run_in_process(tmp_path, monkeypatch, capsys, guards, needles, minimum)

        expected = []
        eligible = [needle for needle in needles if len(needle) >= minimum]
        for guard in guards:
            fragments = [part.strip() for part in guard.split("{}") if len(part.strip()) >= minimum]
            pinned = False
            for needle in eligible:
                if needle in guard:
                    pinned = True
                    break
                if fragments:
                    cursor = 0
                    for fragment in fragments:
                        found = needle.find(fragment, cursor)
                        if found < 0:
                            break
                        cursor = found + len(fragment)
                    else:
                        pinned = True
                        break
            if not pinned:
                expected.append(guard)
        assert actual == expected


def test_guard_matching_shared_prefixes_and_separate_needles(tmp_path, monkeypatch, capsys):
    guards = [
        "{placeholder_zero}",                  # no fragment and no test needle
        "error: account locked",               # shared-prefix needle at the end
        "error: account opened",               # one guard per needle sharing this prefix,
        "start: account closed and archived",  # so losing any indexed needle fails regardless
        "account frozen since yesterday",      # of the set's iteration order
        "error: account",                      # shared prefix alone is insufficient
        "payment failed {x} card declined",    # fragments only in separate needles
        "stock missing {x} retry later",       # fragments reversed in one needle
        "session ended {x} login again",        # fragments in order in one needle
        "first-part-end\x00start-second-part {x}",       # NUL occurs only between two needles
        "third-part\x00fourth-part {x}",       # NUL is inside an actual needle
    ]
    needles = [
        "account opened",
        "account locked",
        "account closed",
        "account frozen",
        "asserted payment failed",
        "asserted card declined",
        "retry later ... stock missing",
        "session ended and login again",
        "prefix first-part-end",
        "start-second-part suffix",
        "see third-part\x00fourth-part here",
    ]
    actual = run_in_process(tmp_path, monkeypatch, capsys, guards, needles, 7)
    assert actual == [
        "{placeholder_zero}",
        "error: account",
        "payment failed {x} card declined",
        "stock missing {x} retry later",
        "first-part-end\x00start-second-part {x}",
    ]


@pytest.mark.parametrize("template", ["alphabravo {x}", "alphabravo {x} charliedelta"])
def test_guard_template_fragment_cannot_join_separate_test_needles(
    tmp_path, monkeypatch, capsys, template
):
    # Cover both possible orders in which the set can join the two needles.
    left, right = "beginning leftpart", "rightpart ending"
    guards = [
        template.replace("alphabravo", "leftpartrightpart").replace("charliedelta", "leftpartrightpart"),
        template.replace("alphabravo", "part endingbeginning").replace("charliedelta", "part endingbeginning"),
    ]
    needles = [left, right]
    assert run_in_process(tmp_path, monkeypatch, capsys, guards, needles, 8) == guards


def test_guard_template_without_test_needles_is_unpinned(tmp_path, monkeypatch, capsys):
    guards = ["single template fragment {x}", "first template part {x} second template part"]
    assert run_in_process(tmp_path, monkeypatch, capsys, guards, [], 12) == guards


@pytest.mark.parametrize("minimum", [-100, 0, 1, 2, 3, 5, 12, 10**30])
def test_adversarial_guard_matching_agrees_with_pairwise_reference(
    tmp_path, monkeypatch, capsys, minimum
):
    rng = random.Random(1550 + minimum % 1000)
    # Split fragments at every placeholder kind, independently of the script's regex.
    holes = ["{}", "{value}", "%s", "$name", "$" + "{name}"]
    splitter = re.compile("|".join(re.escape(hole) for hole in holes))
    alphabet = ["a", "a", "A", "b", "\x00", "é", "É", "e\u0301", "\U0001f600", " "]
    for iteration in range(8):
        def text(size):
            return "".join(rng.choice(alphabet) for _ in range(size))

        needles = []
        for _ in range(0 if iteration == 0 else rng.randint(1, 10)):
            if 0 < minimum < 20:
                size = rng.choice([minimum - 1, minimum, minimum + 1, minimum + 4])
            else:
                size = rng.randint(0, 8)
            needles.append(text(size))
        needles += needles[:2]  # duplicate needles
        guards = ["{}"]
        for _ in range(24):
            parts = []
            for _ in range(rng.randint(1, 4)):
                choice = rng.random()
                if len(needles) >= 2 and choice < 0.3:
                    parts.append(needles[0] + "\x00" + needles[1])
                elif needles and choice < 0.8:
                    needle = rng.choice(needles)
                    start = rng.randrange(len(needle) + 1)
                    end = rng.randint(start, len(needle))
                    parts.append(needle[start:end])
                else:
                    parts.append(text(rng.randint(0, min(max(minimum, 3) + 2, 14))))
            if rng.random() < 0.15:
                parts = [part.swapcase() for part in parts]
            if len(parts) == 1 and rng.random() < 0.6:
                guard = text(rng.randint(0, 2)) + parts[0] + text(rng.randint(0, 2))
            else:
                guard = "".join(
                    (rng.choice(holes) if i else "") + " " + part + " "
                    for i, part in enumerate(parts)
                )
                if rng.random() < 0.4:
                    guard = rng.choice(holes) + guard
                if rng.random() < 0.4:
                    guard += rng.choice(holes)
            guards.append(guard)  # The CLI ignores empty guard literals here.
        guards += guards[:2]

        actual = run_in_process(tmp_path, monkeypatch, capsys, guards, needles, minimum)
        expected = []
        eligible = [needle for needle in needles if len(needle) >= minimum]
        for guard in dict.fromkeys(guards):
            if not guard:
                continue
            fragments = [
                part.strip() for part in splitter.split(guard)
                if len(part.strip()) >= minimum
            ]
            pinned = False
            for needle in eligible:
                if needle in guard:
                    pinned = True
                    break
                if not fragments:
                    continue
                cursor = 0
                for fragment in fragments:
                    found = needle.find(fragment, cursor)
                    if found < 0:
                        break
                    cursor = found + len(fragment)
                else:
                    pinned = True
                    break
            if not pinned:
                expected.append(guard)
        assert actual == expected


def test_multi_fragment_template_with_nul_uses_individual_needles(
    tmp_path, monkeypatch, capsys
):
    guards = [
        "left\x00middle {x} final ending",
        "{x} final ending %s left\x00middle",
        "cross-left\x00cross-right {x} final ending",
        "{x} cross-left\x00cross-right %s final ending",
    ]
    needles = [
        "prefix LEFT left\x00middle and final ending",
        "final ending then left\x00middle",
        "prefix cross-left",
        "cross-right suffix",
    ]
    assert run_in_process(tmp_path, monkeypatch, capsys, guards, needles, 5) == guards[2:]


@pytest.mark.parametrize(
    "template,reverse_needle",
    [
        ("{x} failure {x} number {x} {i:04d}", None),
        ("failure number {i:04d} occurred here {x}", "asserted: failure number 9999 occurred here"),
        (
            "failure number {i:04d} {x} another missing fragment",
            "asserted: failure number 9999 and another missing fragment",
        ),
    ],
    ids=["zero-fragment", "single-fragment", "multi-fragment"],
)
def test_guard_matching_avoids_scanning_every_test_for_every_guard(
    tmp_path, monkeypatch, capsys, template, reverse_needle
):
    needles = [f"needle{i:04d} asserted text" for i in range(200)]
    unpinned = [template.replace("{i:04d}", f"{i:04d}") for i in range(50)]
    guards = [*unpinned, "error: needle0007 asserted text"]
    if reverse_needle is not None:
        needles.append(reverse_needle)
        guards.append(template.replace("{i:04d}", "9999"))

    visits = 0

    class CountedSet(set):
        def __iter__(self):
            nonlocal visits
            for value in super().__iter__():
                if value in test_needles:
                    visits += 1
                yield value

    test_needles = set(needles)

    def setup(mod):
        monkeypatch.setattr(mod, "set", CountedSet, raising=False)

    actual = run_in_process(tmp_path, monkeypatch, capsys, guards, needles, 12, setup=setup)
    assert actual == unpinned
    # Building the index and the joined test strings scans the test strings a
    # constant number of times, independent of the number of guard messages.
    assert 0 < visits <= 3 * len(needles), (visits, len(needles), len(guards))
