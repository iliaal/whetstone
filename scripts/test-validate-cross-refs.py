"""Regression checks for the shell cross-reference gate's error scan."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("validate-cross-refs.sh")


class CrossReferenceScanTest(unittest.TestCase):
    def run_gate(self, broken=()):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / "scripts"
            scripts.mkdir()
            shutil.copyfile(SCRIPT, scripts / SCRIPT.name)
            plugin = root / "plugins/whetstone"
            for component in ("agents", "commands", "skills/ia-known-skill"):
                (plugin / component).mkdir(parents=True)
            (plugin / "agents/ia-known-agent.md").write_text("# Agent\n", encoding="utf-8")
            agent_ref = "ia-missing-agent" if "agent" in broken else "ia-known-agent"
            command_skill = "ia-missing-command-skill" if "command_skill" in broken else "ia-known-skill"
            agent_skill = "ia-missing-agent-skill" if "agent_skill" in broken else "ia-known-skill"
            (plugin / "commands/ia-demo.md").write_text(
                f"Use agents/{agent_ref}.md and skills/{command_skill}/.\n", encoding="utf-8"
            )
            (plugin / "agents/ia-demo.md").write_text(
                f"Use skills/{agent_skill}/.\n", encoding="utf-8"
            )
            # Isolate shell aggregation from Markdown parsing and its dependencies.
            helper = root / "distillery/scripts/markdown_links.py"
            helper.parent.mkdir(parents=True)
            helper.write_text("print('Markdown helper ran')\n", encoding="utf-8")
            return subprocess.run(
                ["bash", "-o", "pipefail", str(scripts / SCRIPT.name)],
                cwd=root,
                env={**os.environ, "LC_ALL": "C"},
                capture_output=True,
                text=True,
                timeout=20,
            )

    def test_reports_each_broken_reference_then_runs_markdown_helper(self):
        result = self.run_gate(broken=("agent", "command_skill", "agent_skill"))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(
            [line.strip() for line in result.stdout.splitlines() if "ERROR:" in line],
            [
                "ERROR: commands/ia-demo.md references unknown agent: ia-missing-agent",
                "ERROR: commands/ia-demo.md references unknown skill: ia-missing-command-skill",
                "ERROR: agents/.../ia-demo.md references unknown skill: ia-missing-agent-skill",
            ],
            result.stdout + result.stderr,
        )
        self.assertIn("Markdown helper ran", result.stdout)
        self.assertIn("FAILED: Cross-reference validation failed.", result.stdout)

    def test_each_scan_finishes_when_its_reference_is_the_only_error(self):
        for kind in ("agent", "command_skill", "agent_skill"):
            with self.subTest(kind=kind):
                result = self.run_gate(broken=(kind,))
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertEqual(result.stdout.count("ERROR:"), 1, result.stdout)
                self.assertIn("Markdown helper ran", result.stdout)
                self.assertIn("FAILED: Cross-reference validation failed.", result.stdout)

    def test_clean_fixture_passes(self):
        result = self.run_gate()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("ERROR:", result.stdout)
        self.assertIn("Markdown helper ran", result.stdout)
        self.assertIn("OK: All cross-references valid.", result.stdout)


if __name__ == "__main__":
    unittest.main()
