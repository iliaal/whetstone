"""Exercise the guard-pins CLI's zero-, one- and multi-fragment matching."""
import importlib.util
from pathlib import Path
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
