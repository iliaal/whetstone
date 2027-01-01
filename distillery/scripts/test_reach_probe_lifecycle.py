"""End-to-end pytest reach probe lifecycle checks."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[2] / "plugins" / "whetstone" / "skills" / "ia-writing-tests" / "scripts"


class ReachProbeLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True, capture_output=True)

    def write(self, name, source):
        path = self.root / name
        path.write_text(source, encoding="utf-8")
        return path

    def run_probe(self, out):
        env = {**os.environ, "REACH_PROBE_OUT": str(out), "PYTHONPATH": str(SCRIPTS),
               "PYTHONDONTWRITEBYTECODE": "1", "PYTEST_ADDOPTS": ""}
        return subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p",
             "pytest_reach_probe", "test_cli.py"],
            cwd=self.root, env=env, capture_output=True, text=True, timeout=60,
        )

    def test_reach_probe_records_setup_call_and_finalizers_with_correct_test_ids(self):
        out = self.root / "reach.jsonl"
        self.write(
            "conftest.py",
            """import subprocess, sys
import pytest

def refused(message, rc=3):
    result = subprocess.run(
        [sys.executable, "-c", "import sys; print(sys.argv[1], file=sys.stderr); sys.exit(int(sys.argv[2]))",
         message, str(rc)], capture_output=True
    )
    assert result.returncode == rc

@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item):
    refused("early setup hook")

@pytest.hookimpl(trylast=True)
def pytest_runtest_teardown(item):
    refused("late teardown hook")

@pytest.hookimpl(hookwrapper=True, specname="pytest_runtest_teardown")
def pytest_runtest_teardown_wrapper(item):
    refused("before teardown wrapper")
    yield
    refused("after teardown wrapper")

@pytest.fixture(scope="session", autouse=True)
def shared():
    refused("session setup")
    yield
    refused("session finalizer")

@pytest.fixture(autouse=True)
def per_test(request):
    refused("fixture setup")
    request.addfinalizer(lambda: refused("fixture finalizer"))
    if request.node.name == "test_failed_setup":
        pytest.fail("intentional setup failure")
    yield
    refused("yield cleanup")

def pytest_sessionfinish(session):
    refused("outside test")

def pytest_runtest_logreport(report):
    if report.when == "teardown":
        refused("report upload")
""",
        )
        self.write(
            "test_cli.py",
            """from conftest import refused

refused("collection")

def test_refusal():
    refused("body")
    refused("success", rc=0)

def test_failed_setup():
    raise AssertionError("body must not run")

def test_next():
    refused("next body")
""",
        )
        result = self.run_probe(out)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("2 passed", result.stdout)
        self.assertIn("1 error", result.stdout)
        rows = [json.loads(line) for line in out.read_text().splitlines()]
        expected = {
            "test_refusal": ["early setup hook", "session setup", "fixture setup", "body",
                             "before teardown wrapper", "yield cleanup", "fixture finalizer",
                             "late teardown hook", "after teardown wrapper"],
            "test_failed_setup": ["early setup hook", "fixture setup", "before teardown wrapper",
                                  "fixture finalizer", "late teardown hook", "after teardown wrapper"],
            "test_next": ["early setup hook", "fixture setup", "next body", "before teardown wrapper",
                          "yield cleanup", "fixture finalizer", "session finalizer",
                          "late teardown hook", "after teardown wrapper"],
        }
        self.assertEqual(
            [(row["test"], row["rc"], row["stderr_first"], row["stderr_last"]) for row in rows],
            [(f"test_cli.py::{name}", 3, message, message)
             for name, messages in expected.items() for message in messages],
        )
        cleanup = {"yield cleanup", "fixture finalizer", "session finalizer", "late teardown hook",
                   "before teardown wrapper", "after teardown wrapper"}
        self.assertEqual(
            [row.get("phase") for row in rows],
            ["teardown" if row["stderr_last"] in cleanup else None for row in rows],
        )
        # Older rows need no phase key; the standalone report still works without pytest.
        report = subprocess.run(
            [sys.executable, "-S", str(SCRIPTS / "pytest_reach_probe.py"), str(out),
             "--grep", "test_failed_setup"],
            cwd=self.root, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertIn("(2 nonzero calls)", report.stdout)
        self.assertIn("last:  fixture setup", report.stdout)
        self.assertIn("teardown rc 3", report.stdout)
        self.assertIn("(4 nonzero calls)", report.stdout)
        self.assertIn("teardown last:  after teardown wrapper", report.stdout)
        self.assertNotIn("test_next", report.stdout)

    def test_report_preserves_old_summary_with_mixed_teardown_rows(self):
        def row(test, rc, first, last, *, teardown=False):
            value = {"test": test, "program": "cli", "rc": rc,
                     "stderr_first": first, "stderr_last": last}
            if teardown:
                value["phase"] = "teardown"
            return value

        rows = [
            row("cleanup_only", 9, "warn", "cleanup only", teardown=True),
            row("mixed", 1, "first guard", "first guard"),
            row("mixed", 4, "old warning", "early cleanup", teardown=True),
            row("legacy", 2, "legacy warning", "legacy refusal"),
            row("mixed", 3, "body warning", "body refusal"),
            row("mixed", 5, "cleanup warning", "last cleanup", teardown=True),
        ]
        out = self.write("mixed.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
        legacy = self.write("legacy.jsonl", "".join(
            json.dumps(r) + "\n" for r in rows if r.get("phase") != "teardown"
        ))

        def report(path, *args):
            result = subprocess.run(
                [sys.executable, "-S", str(SCRIPTS / "pytest_reach_probe.py"),
                 str(path), *args], capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout

        old = report(legacy)
        self.assertEqual(
            old,
            "mixed\n    rc 3  cli  (2 nonzero calls)\n"
            "    last:  body refusal\n    first: body warning\n"
            "legacy\n    rc 2  cli  (1 nonzero calls)\n"
            "    last:  legacy refusal\n    first: legacy warning\n",
        )
        self.assertEqual(
            report(out),
            old.replace("legacy\n", "    teardown rc 5  cli  (2 nonzero calls)\n"
                        "    teardown last:  last cleanup\n"
                        "    teardown first: cleanup warning\nlegacy\n", 1)
            + "cleanup_only\n    teardown rc 9  cli  (1 nonzero calls)\n"
            "    teardown last:  cleanup only\n    teardown first: warn\n",
        )
        self.assertEqual(
            report(out, "--grep", "mixed"),
            "mixed\n    rc 3  cli  (2 nonzero calls)\n"
            "    last:  body refusal\n    first: body warning\n"
            "    teardown rc 5  cli  (2 nonzero calls)\n"
            "    teardown last:  last cleanup\n    teardown first: cleanup warning\n",
        )

    def test_reach_probe_output_survives_a_changed_directory_and_environment(self):
        self.write(
            "test_cli.py",
            """import os, subprocess, sys

def refused():
    subprocess.run([sys.executable, "-c", "raise SystemExit(4)"], capture_output=True)

def test_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    refused()

def test_environment(monkeypatch):
    monkeypatch.delenv("REACH_PROBE_OUT")
    refused()
""",
        )
        result = self.run_probe("reach.jsonl")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        rows = [json.loads(line) for line in (self.root / "reach.jsonl").read_text().splitlines()]
        self.assertEqual([row["test"] for row in rows], ["test_cli.py::test_directory", "test_cli.py::test_environment"])

    def test_reach_probe_teardown_append_failure_signals_incomplete(self):
        out = self.root / "reach.jsonl"
        self.write(
            "conftest.py",
            """import os, subprocess, sys
from pathlib import Path
import pytest

@pytest.fixture(autouse=True)
def invalidate_probe_in_finalizer():
    yield
    out = Path(os.environ["REACH_PROBE_OUT"])
    out.unlink()
    out.mkdir()
    result = subprocess.run([sys.executable, "-c", "raise SystemExit(4)"], capture_output=True)
    assert result.returncode == 4
""",
        )
        self.write("test_cli.py", "def test_refusal():\n    pass\n")
        result = self.run_probe(out)
        self.assertTrue(out.is_dir())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("1 passed", result.stdout)
        self.assertIn("reach probe evidence incomplete: test_cli.py::test_refusal", result.stdout)
