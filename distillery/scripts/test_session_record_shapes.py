"""Exercise both session readers against malformed JSONL envelopes."""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import distiller


def record(role, text):
    return {"sessionId": "clean-session", "type": role, "message": {
        "role": role, "content": text,
    }}


def write_records(path, records):
    path.write_text("".join(json.dumps(value) + "\n" for value in records), encoding="utf-8")


class SessionRecordShapes(unittest.TestCase):
    def test_nonobject_records_and_messages_do_not_hide_valid_results(self):
        first = record("user", "Please compare the inventory reports.")
        second = record("assistant", "The two reports list the same widgets.")
        third = record("user", "The inventory has a missing diagram entry.")
        bad_values = (None, [], "not an object", 42, True)
        bad_records = [*bad_values, *(
            {"type": "user", "sessionId": "not-a-session", "message": value}
            for value in bad_values
        ), {"type": "assistant", "message": None}]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            project = root / "projects" / "demo-project"
            project.mkdir(parents=True)
            path = project / "trace.jsonl"
            with (
                patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ""}),
                patch.multiple(
                    distiller, CLAUDE_PROJECTS_DIR=project.parent,
                    EVAL_DATA_DIR=root / ".eval-data", MANIFEST_PATH=root / "manifest.json",
                ),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                write_records(path, [first, second, third])
                clean_parse = distiller._parse_session(path)
                clean_harvest = distiller.harvest_sessions()
                self.assertEqual(clean_harvest["total_examples"], 1)
                dataset = Path(clean_harvest["skills"]["_unattributed"]["path"])
                clean_bytes = dataset.read_bytes()

                for bad in bad_records:
                    write_records(path, [bad, first, second, bad, third])
                    with self.subTest(reader="parse", bad=bad):
                        self.assertEqual(distiller._parse_session(path), clean_parse)
                    with self.subTest(reader="harvest", bad=bad):
                        self.assertEqual(distiller.harvest_sessions(), clean_harvest)
                        self.assertEqual(dataset.read_bytes(), clean_bytes)

    def test_harvest_caps_displayed_groups_without_capping_flagged_count(self):
        reads = [
            {"type": "tool_use", "name": "Read",
             "input": {"file_path": f"/home/fixture/inventory/row-{i:02}.py"}}
            for i in range(22)
        ]
        routine = {"type": "tool_use", "name": "Bash",
                   "input": {"command": "git status --short"}}
        unique = {"type": "tool_use", "name": "Read",
                  "input": {"file_path": "/srv/inventory/one-read.py"}}
        # Append tied groups in observation order. The routine command is a
        # hidden group but must still be excluded from the flagged total.
        rows = [
            record("user", "Compare the weekly inventory reports."),
            record("assistant", reads + [routine, unique]),
            record("assistant", reads + [routine]),
            record("assistant", reads + [routine]),
            record("user", "Thanks, include the per-region totals."),
        ]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            project = root / "projects" / "demo-project"
            project.mkdir(parents=True)
            write_records(project / "trace.jsonl", rows)
            with (
                patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ""}),
                patch.multiple(
                    distiller, CLAUDE_PROJECTS_DIR=project.parent,
                    EVAL_DATA_DIR=root / ".eval-data", MANIFEST_PATH=root / "manifest.json",
                ),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                report = distiller.harvest_sessions()
            dataset = Path(report["skills"]["_unattributed"]["path"])
            repeated = json.loads(dataset.read_text())["repeated_calls"]
            self.assertEqual(repeated["over_threshold"], 22)
            self.assertEqual(repeated["groups"], [
                {"category": "read", "tool": "Read", "key": f"~/inventory/row-{i:02}.py",
                 "count": 3, "routine": False, "flagged": True}
                for i in range(20)
            ])


if __name__ == "__main__":
    unittest.main()
