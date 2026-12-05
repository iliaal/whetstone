"""Work-sharing regression for the distillery's undertrigger report."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import distiller


class UndertriggerTokenizationTests(unittest.TestCase):
    def test_tokenizes_each_eligible_session_once_and_preserves_sample_order(self):
        task = "Widget calibration harness tuning diagnostics profiling"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plugin = root / "plugin"
            for skill in ("skill-a", "skill-b"):
                folder = plugin / "skills" / skill
                folder.mkdir(parents=True)
                (folder / "SKILL.md").write_text(
                    f"---\nname: {skill}\ndescription: {task}\n---\n", encoding="utf-8"
                )

            eval_dir = root / "eval"
            injected = ["origin", "helper", "origin"]
            rows = [
                {
                    "session_id": f"session-{i}",
                    "task_input": task,
                    "skill_version": "1.0.0" if i == 0 else "2.0.0",
                    "injected_skills": [{"skill": name} for name in injected],
                }
                for i in range(5)
            ]
            for owner in ("helper", "origin"):
                folder = eval_dir / owner
                folder.mkdir(parents=True)
                (folder / "sessions.jsonl").write_text(
                    "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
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
                patch.object(distiller._re, "findall", wraps=distiller._re.findall) as findall,
            ):
                report = distiller.analyze_undertriggers(min_examples=1)

        self.assertEqual(report["corpus_examples"], 5)
        candidates = report["candidates"]
        self.assertEqual([row["skill"] for row in candidates], ["skill-b", "skill-a"])
        for row, first, hits in zip(candidates, (0, 1), (5, 4), strict=True):
            self.assertEqual(row["no_fire"], hits)
            self.assertEqual(row["high_overlap_no_fire"], hits)
            self.assertEqual(row["mean_overlap"], 6.0)
            self.assertEqual(
                [sample["session_id"] for sample in row["samples"]],
                [f"session-{i}" for i in range(first, first + 3)],
            )
            self.assertEqual([sample["fired_for"] for sample in row["samples"]], [injected] * 3)

        tokenizations = sum(call.args[1] == task.lower() for call in findall.call_args_list)
        self.assertEqual(tokenizations, 5)
