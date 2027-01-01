"""Deterministic scans need not retain previously scanned markdown bodies."""

import tracemalloc
from pathlib import Path
from unittest import mock

import pytest

import distiller


def test_tier_one_retains_paths_not_corpus(tmp_path, monkeypatch):
    body = "# Calibration guide\n" + "Measure the widget against the reference.\n" * 500
    for i in range(48):
        (tmp_path / f"{i:02}.md").write_text(body)
    request = mock.Mock(side_effect=AssertionError("Tier 1 must not request a judge"))
    monkeypatch.setattr(distiller, "_claude_cli_request", request)
    # Warm the regex cache outside the measurement.
    distiller.scan_injection(paths=[str(tmp_path / "00.md")])
    tracemalloc.start()
    try:
        report = distiller.scan_injection(paths=[str(tmp_path)])
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert report["files_scanned"] == 48
    assert report["passed"] and not report["findings"]
    assert peak < len(body) * 24
    request.assert_not_called()


@pytest.mark.parametrize("judge", [False, True])
def test_path_counts_and_full_judge_body(tmp_path, monkeypatch, judge):
    first = tmp_path / "first.md"
    second = tmp_path / "second.md"
    unreadable = tmp_path / "unreadable.md"
    first.write_text("# Calibration\nMeasure a widget.\n")
    second.write_text("# Inspection\nInspect a gauge.\n")
    unreadable.write_text("Not read")
    read_text = Path.read_text

    def read(path, *args, **kwargs):
        if path == unreadable:
            raise OSError("synthetic read failure")
        return read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read)
    request = mock.Mock(return_value={"status": "ok", "response": '{"verdict":"clean"}'})
    monkeypatch.setattr(distiller, "_claude_cli_request", request)
    report = distiller.scan_injection(paths=[str(tmp_path), str(first)], judge=judge)
    assert report["files_scanned"] == 2  # duplicate counted once, unreadable omitted
    assert report["passed"]
    assert not report["findings"]
    assert request.call_count == (3 if judge else 0)
    if judge:
        prompts = [call.args[0] for call in request.call_args_list]
        assert sum("Measure a widget." in prompt for prompt in prompts) == 2
        assert sum("Inspect a gauge." in prompt for prompt in prompts) == 1
