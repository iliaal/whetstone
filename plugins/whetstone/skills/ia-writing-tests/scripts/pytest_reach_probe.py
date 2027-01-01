"""Pytest plugin: record every nonzero subprocess result per test.

Answers "which guard actually refused?" for suites that drive a CLI through
`subprocess` (`run`, or `Popen(...).communicate()`). Each nonzero result becomes one JSON line: test node id, argv[0]
basename, exit code, and the first and last non-empty stderr lines.

    PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<skill>/scripts REACH_PROBE_OUT=/tmp/reach.jsonl \
        pytest -p pytest_reach_probe <candidate tests>

    python3 <skill>/scripts/pytest_reach_probe.py /tmp/reach.jsonl [--grep TEXT]

The probe records fixture setup, the test body, and fixture teardown. The second form
prints the LAST nonzero setup/body call per test and its last stderr line (the
refusal, after any warnings). Teardown rows carry phase=teardown and appear in
a separate last-call summary and count, including when only cleanup refused;
cleanup never replaces the setup/body refusal. An append failure leaves the
subprocess result intact and marks reach evidence incomplete in the pytest terminal summary. The output file is
truncated once per session, so rows from an earlier run never mix in. Without
REACH_PROBE_OUT it is reach-probe-<pid>.jsonl in the system temp directory, and the path
is printed in the terminal summary. It works under xdist: the controller truncates and
picks the path, and each worker appends its own lines. A test module that binds `from subprocess
import Popen` before the plugin loads still goes through the patched method, because
the patch is on the class.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

_current_item = None
_in_teardown = False
_output = Path()  # absolute once configured: a test may change directory or environment
_recording_disabled = False
_recording_errors: set[str] = set()
_original_communicate = subprocess.Popen.communicate


def _refusal_lines(data: object) -> tuple[str, str]:
    """First and last non-empty stderr lines; a refusal usually ends the stream after warnings."""
    if isinstance(data, bytes):
        data = data.decode("utf-8", "replace")
    if not isinstance(data, str):
        return "", ""
    if len(data) <= 4096:
        lines = [line.strip() for line in data.splitlines() if line.strip()]
        return (lines[0][:400], lines[-1][:400]) if lines else ("", "")

    start = _skip_leading_space(data, 0, len(data))
    end = _skip_trailing_space(data, start, len(data))
    if start == end:
        return "", ""

    # Match str.splitlines(), including Unicode line separators and CRLF.
    # Tighten bounds after each match, rather than creating every log line.
    first_end, last_start = end, start
    for separator in "\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029":
        first = data.find(separator, start, first_end)
        if first != -1:
            first_end = first
        last = data.rfind(separator, last_start, end)
        if last != -1:
            last_start = last + 1

    first_end = _skip_trailing_space(data, start, first_end)
    last_start = _skip_leading_space(data, last_start, end)
    return data[start:min(first_end, start + 400)], data[last_start:min(end, last_start + 400)]


def _skip_leading_space(data: str, start: int, end: int) -> int:
    while start < end:
        chunk = data[start:min(start + 4096, end)]
        remaining = len(chunk.lstrip())
        start += len(chunk) - remaining
        if remaining:
            break
    return start


def _skip_trailing_space(data: str, start: int, end: int) -> int:
    while end > start:
        chunk = data[max(start, end - 4096):end]
        remaining = len(chunk.rstrip())
        end -= len(chunk) - remaining
        if remaining:
            break
    return end


def _recording_communicate(self, *args, **kwargs):
    global _recording_disabled

    result = _original_communicate(self, *args, **kwargs)
    item = _current_item
    if self.returncode not in (0, None) and item is not None and not _recording_disabled:
        argv = self.args
        first, last = _refusal_lines(result[1] if isinstance(result, tuple) else None)
        head = argv[0] if isinstance(argv, list | tuple) and argv else argv
        row = {
            "test": item.nodeid,
            "program": os.path.basename(os.fsdecode(head))
            if isinstance(head, str | bytes | os.PathLike)
            else str(head),
            "rc": self.returncode,
            "stderr_first": first,
            "stderr_last": last,
        }
        if _in_teardown:
            row["phase"] = "teardown"
        try:
            with _output.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(row) + "\n")
        except OSError as error:
            _recording_disabled = True
            # Test report properties carry diagnostics back from xdist workers.
            item.user_properties.append(("reach_probe_error", f"{item.nodeid}: {error}"))
    return result


def pytest_configure(config):
    global _output, _recording_disabled
    _recording_disabled = False
    _recording_errors.clear()
    default = Path(tempfile.gettempdir()) / f"reach-probe-{os.getpid()}.jsonl"
    _output = Path(os.environ.get("REACH_PROBE_OUT") or default).absolute()
    if not hasattr(config, "workerinput"):
        # xdist workers inherit the environment, so they append to the controller's file.
        os.environ["REACH_PROBE_OUT"] = str(_output)
        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
        os.close(os.open(_output, flags, 0o600))
    subprocess.Popen.communicate = _recording_communicate


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    if not hasattr(config, "workerinput"):
        terminalreporter.write_line(f"reach probe rows: {_output}")
        for error in sorted(_recording_errors):
            terminalreporter.write_line(f"reach probe evidence incomplete: {error}", yellow=True)


def pytest_runtest_logreport(report):
    for key, value in report.user_properties:
        if key == "reach_probe_error":
            _recording_errors.add(value)


def pytest_unconfigure(config):
    subprocess.Popen.communicate = _original_communicate


def _report() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="summarise a reach-probe JSONL file")
    parser.add_argument("jsonl")
    parser.add_argument("--grep", help="only tests whose id contains TEXT")
    args = parser.parse_args()
    last: dict[str, dict] = {}
    calls: dict[str, int] = {}
    teardown_last: dict[str, dict] = {}
    teardown_calls: dict[str, int] = {}
    for line in Path(args.jsonl).read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        test = row["test"]
        if row.get("phase") == "teardown":
            teardown_last[test] = row
            teardown_calls[test] = teardown_calls.get(test, 0) + 1
        else:
            last[test] = row
            calls[test] = calls.get(test, 0) + 1

    def print_summary(row: dict, count: int, prefix: str = "") -> None:
        print(
            f"    {prefix}rc {row['rc']}  {row['program']}  ({count} nonzero calls)"
            f"\n    {prefix}last:  {row['stderr_last']}"
        )
        if row["stderr_first"] != row["stderr_last"]:
            print(f"    {prefix}first: {row['stderr_first']}")

    # Preserve the first-seen order and last/count summary of legacy rows.
    # Tests with teardown-only evidence follow the ordinary summaries.
    for test in dict.fromkeys([*last, *teardown_last]):
        if args.grep and args.grep not in test:
            continue
        print(test)
        if test in last:
            print_summary(last[test], calls[test])
        if test in teardown_last:
            print_summary(teardown_last[test], teardown_calls[test], "teardown ")
    return 0


if __name__ == "__main__":
    raise SystemExit(_report())
else:
    # The standalone JSONL reporter does not require pytest to be installed.
    import pytest

    # Report hooks between phases can run unrelated subprocesses.
    @pytest.hookimpl(hookwrapper=True, tryfirst=True)
    def _record_phase(item):
        global _current_item
        previous = _current_item
        _current_item = item
        try:
            yield
        finally:
            _current_item = previous

    pytest_runtest_setup = pytest_runtest_call = _record_phase

    @pytest.hookimpl(hookwrapper=True, tryfirst=True)
    def pytest_runtest_teardown(item, nextitem):
        global _in_teardown
        previous = _in_teardown
        _in_teardown = True
        try:
            yield from _record_phase(item)
        finally:
            _in_teardown = previous
