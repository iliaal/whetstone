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


    def test_ranks_by_exact_rate_and_keeps_equal_rates_in_owner_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            eval_dir = root / "eval"
            plugin = root / "plugin"
            cases = (("a-low", 500, 1000), ("b-high", 501, 1001), ("c-equal", 1002, 2002))
            for name, irrelevant, total in cases:
                skill = plugin / "skills" / name
                skill.mkdir(parents=True)
                (skill / "SKILL.md").write_text(
                    "---\ndescription: Widget calibration\n---\n", encoding="utf-8"
                )
                folder = eval_dir / name
                folder.mkdir(parents=True)
                unrelated = json.dumps({"task_input": "Archive invoices", "signal": "negative"})
                relevant = json.dumps({"task_input": "Widget calibration", "signal": "positive"})
                (folder / "sessions.jsonl").write_text(
                    (unrelated + "\n") * irrelevant + (relevant + "\n") * (total - irrelevant),
                    encoding="utf-8",
                )
            with patch.multiple(
                distiller, EVAL_DATA_DIR=eval_dir, PLUGIN_DIR=plugin, MANIFEST_PATH=root / "absent"
            ):
                report = distiller.analyze_misfires()

        self.assertEqual(report["total_examples"], 4003)
        self.assertEqual(
            [(row["skill"], row["irrelevant"], row["injected"], row["misfire_rate"])
             for row in report["misfires"]],
            [("b-high", 501, 1001, 0.5), ("c-equal", 1002, 2002, 0.5),
             ("a-low", 500, 1000, 0.5)],
        )


    def test_owner_metadata_prepared_only_for_relevant_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            eval_dir = root / "eval"
            plugin = root / "plugin"
            for name in ("a-current", "b-old", "C-missing", "d-unused"):
                folder = plugin / "skills" / name
                folder.mkdir(parents=True)
                description = "Archive invoices" if name == "b-old" else "Widget calibration"
                (folder / "SKILL.md").write_text(
                    f"---\ndescription: {description}\n---\n", encoding="utf-8"
                )
            rows = [
                {"task_input": "Widget calibration", "signal": "positive",
                 "skill_version": "2.0.0", "model_id": "current-model"},
                {"task_input": "Archive invoices", "signal": "negative",
                 "skill_version": "2.0.0", "model_id": "current-model"},
                {"task_input": "Widget calibration", "signal": "positive",
                 "skill_version": "1.0.0", "model_id": "retired-model"},
                {"task_input": "Widget calibration", "signal": "positive",
                 "skill_version": "2.0.0", "model_id": None},
            ]
            for name in ("a-current", "b-old", "c-missing"):
                folder = eval_dir / name
                folder.mkdir(parents=True)
                (folder / "sessions.jsonl").write_text(
                    "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
                )
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({
                "model_baseline_prefix": "current",
                "skills": {
                    "a-current": {"content_changed": "3.0.0", "pattern_changed": "2.0.0"},
                    "b-old": {"pattern_changed": "9.0.0"},
                },
            }), encoding="utf-8")
            read_text = Path.read_text
            reads = []

            def track_read(path, *args, **kwargs):
                if path.name == "SKILL.md":
                    reads.append(path.parent.name)
                return read_text(path, *args, **kwargs)

            with (
                patch.multiple(
                    distiller, EVAL_DATA_DIR=eval_dir, PLUGIN_DIR=plugin, MANIFEST_PATH=manifest
                ),
                patch.object(Path, "read_text", new=track_read),
                patch.object(distiller, "_staleness_rules", wraps=distiller._staleness_rules) as rules,
            ):
                report = distiller.analyze_misfires(min_examples=1)
                self.assertEqual([call.args[0] for call in rules.call_args_list],
                                 ["a-current", "b-old", "c-missing"])
                self.assertEqual(reads, ["a-current"])
                by_skill = {row["skill"]: row for row in report["misfires"]}
                self.assertEqual(report["total_examples"], 7)
                self.assertEqual((by_skill["a-current"]["injected"],
                                  by_skill["a-current"]["relevant"]), (3, 2))
                self.assertEqual((by_skill["c-missing"]["injected"],
                                  by_skill["c-missing"]["relevant"]), (4, 0))
                self.assertNotIn("b-old", by_skill)
                reads.clear()
                rules.reset_mock()
                report = distiller.analyze_misfires(min_examples=1, include_stale=True)
                self.assertEqual(rules.call_count, 0)
                self.assertEqual(reads, ["a-current", "b-old"])
                self.assertEqual(report["total_examples"], 12)
                self.assertEqual({row["skill"]: row["relevant"] for row in report["misfires"]},
                                 {"a-current": 3, "b-old": 1, "c-missing": 0})
                # A subsequent invocation rereads the manifest and owner metadata.
                reads.clear()
                manifest.unlink()
                report = distiller.analyze_misfires(min_examples=1)
                self.assertEqual(reads, ["a-current", "b-old"])
                self.assertEqual(report["total_examples"], 12)


    def test_unrelated_skill_read_failure_does_not_abort_misfire_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            eval_dir = root / "eval"
            plugin = root / "plugin"
            for name in ("current", "stale", "unused"):
                folder = plugin / "skills" / name
                folder.mkdir(parents=True)
                if name == "current":
                    (folder / "SKILL.md").write_text(
                        "---\ndescription: Widget calibration\n---\n", encoding="utf-8"
                    )
                else:
                    # An invalid/unreadable path must not abort unrelated reports.
                    (folder / "SKILL.md").mkdir()
            for name in ("current", "stale"):
                folder = eval_dir / name
                folder.mkdir(parents=True)
                row = {"task_input": "Widget calibration", "skill_version": "1.0.0"}
                (folder / "sessions.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({
                "skills": {"stale": {"pattern_changed": "2.0.0"}},
            }), encoding="utf-8")
            with patch.multiple(
                distiller, EVAL_DATA_DIR=eval_dir, PLUGIN_DIR=plugin, MANIFEST_PATH=manifest
            ):
                report = distiller.analyze_misfires(min_examples=1)
                self.assertEqual(report["total_examples"], 1)
                self.assertEqual(report["misfires"][0]["skill"], "current")
                self.assertEqual(report["misfires"][0]["relevant"], 1)
                # Errors in an actual participating skill still surface.
                with self.assertRaises(OSError):
                    distiller.analyze_misfires(min_examples=1, include_stale=True)
