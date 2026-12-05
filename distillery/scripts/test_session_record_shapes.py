"""Exercise both session readers against malformed JSONL envelopes."""
import contextlib
import io
import json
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
                patch.multiple(
                    distiller, CLAUDE_PROJECTS_DIR=project.parent,
                    EVAL_DATA_DIR=root / ".eval-data", MANIFEST_PATH=root / "manifest.json",
                ),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                write_records(path, [first, second, third])
                clean_parse = distiller._parse_session(path)
                clean_harvest = distiller.harvest_sessions()
                clean_signals = distiller.discover_signals()
                self.assertEqual(clean_harvest["total_examples"], 1)
                self.assertGreater(clean_signals["total_unmatched_with_hints"], 0)
                dataset = Path(clean_harvest["skills"]["_unattributed"]["path"])
                clean_bytes = dataset.read_bytes()

                for bad in bad_records:
                    write_records(path, [bad, first, second, bad, third])
                    with self.subTest(reader="parse", bad=bad):
                        self.assertEqual(distiller._parse_session(path), clean_parse)
                    with self.subTest(reader="harvest", bad=bad):
                        self.assertEqual(distiller.harvest_sessions(), clean_harvest)
                        self.assertEqual(dataset.read_bytes(), clean_bytes)
                    with self.subTest(reader="signal discovery", bad=bad):
                        self.assertEqual(distiller.discover_signals(), clean_signals)


if __name__ == "__main__":
    unittest.main()
