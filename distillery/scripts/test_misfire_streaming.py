"""Regression coverage for streaming the distillery's misfire report."""

import gc
import json
import tempfile
import unittest
import weakref
from pathlib import Path
from unittest.mock import patch

import distiller


class _TrackedRow(dict):
    pass


class MisfireStreamingTests(unittest.TestCase):
    def test_report_does_not_retain_prior_session_rows(self):
        refs = []
        peak = 0
        decode_json = json.loads

        def decode_row(text, *args, **kwargs):
            nonlocal peak
            row = decode_json(text, *args, **kwargs)
            if "agent_output" in row:
                row = _TrackedRow(row)
                refs.append(weakref.ref(row))
                gc.collect()
                peak = max(peak, sum(ref() is not None for ref in refs))
            return row

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            eval_dir = root / "eval"
            plugin = root / "plugin"
            tasks = ("widget calibration", "unrelated invoices")
            rows = [
                {
                    "task_input": tasks[i % 2],
                    "agent_output": f"result {i}",
                    "signal": "positive" if i % 2 == 0 else "negative",
                    "skill_version": "1.0.0" if i == 0 else "2.0.0",
                    "injected_skills": [{"skill": "skill-a"}, {"skill": "skill-b"}],
                }
                for i in range(12)
            ]
            for skill, records in (("skill-a", rows), ("skill-b", rows[:4])):
                folder = plugin / "skills" / skill
                folder.mkdir(parents=True)
                (folder / "SKILL.md").write_text(
                    f"---\nname: {skill}\ndescription: Widget calibration\n---\n", encoding="utf-8"
                )
                folder = eval_dir / skill
                folder.mkdir(parents=True)
                (folder / "sessions.jsonl").write_text(
                    "".join(json.dumps(row) + "\n" for row in records), encoding="utf-8"
                )
            manifest = root / "manifest.json"
            manifest.write_text(
                json.dumps({"skills": {"skill-a": {"pattern_changed": "2.0.0"}}}),
                encoding="utf-8",
            )
            with (
                patch.multiple(
                    distiller, EVAL_DATA_DIR=eval_dir, PLUGIN_DIR=plugin, MANIFEST_PATH=manifest
                ),
                patch.object(distiller.json, "loads", new=decode_row),
            ):
                report = distiller.analyze_misfires(min_examples=1)

        self.assertEqual(len(refs), 16)
        self.assertEqual(report["total_examples"], 15)
        a, b = report["misfires"]
        self.assertEqual((a["skill"], a["injected"], a["relevant"], a["irrelevant"]),
                         ("skill-a", 11, 5, 6))
        self.assertEqual(a["top_co_injected"], [{"skill": "skill-b", "count": 11}])
        self.assertEqual(a["irrelevant_samples"], [tasks[1]] * 3)
        self.assertEqual((b["skill"], b["injected"], b["relevant"], b["irrelevant"]),
                         ("skill-b", 4, 2, 2))
        self.assertEqual(b["top_co_injected"], [{"skill": "skill-a", "count": 4}])
        # The iterator may decode the next row while the loop holds its current row.
        self.assertLessEqual(peak, 2)
