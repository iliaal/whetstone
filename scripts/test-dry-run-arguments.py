"""Check dry-run argument handling without touching real tool homes."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parent
INVALID = [("--dry-rnu",), ("--dry-run", "extra"), ("",),
           ("extra", "--dry-run"), ("--dry-run", "--dry-run")]


class DryRunArguments(unittest.TestCase):
    def fixture(self, root, script):
        scripts = root / "checkout" / "scripts"
        scripts.mkdir(parents=True)
        source = scripts.parent / "plugins" / "whetstone" / "skills"
        source.mkdir(parents=True)
        home = root / "home"
        bin_dir = root / "bin"
        bin_dir.mkdir()
        # Prevent a real Codex CLI from reading config or refreshing anything.
        fake_codex = bin_dir / "codex"
        fake_codex.write_text('#!/bin/sh\nprintf "{}\\n"\n')
        fake_codex.chmod(0o755)
        shutil.copyfile(SCRIPTS / script, scripts / script)
        helper = scripts / "configure-codex-skill-sources.py"
        helper.write_text('from pathlib import Path\n(Path.home() / "helper-ran").touch()\n')

        if script == "mirror-to-ai-skills.sh":
            repo = home / "ai" / "ai-skills"
            owned = repo / "skills" / "retired"
            owned.mkdir(parents=True)
            (owned / "SKILL.md").write_text("preserve\n")
            subprocess.run(["git", "init", "-q", "-b", "master", str(repo)], check=True)
        else:
            skills = home / ".agents" / "skills"
            skills.mkdir(parents=True)
            owned = skills / "ia-retired"
            owned.symlink_to(source / owned.name)

        return scripts / script, home, bin_dir, owned

    def test_modes(self):
        for script in ("sync-to-tools.sh", "mirror-to-ai-skills.sh"):
            for args in [(), ("--dry-run",), *INVALID]:
                with self.subTest(script=script, args=args), tempfile.TemporaryDirectory() as tmp:
                    path, home, bin_dir, owned = self.fixture(Path(tmp), script)
                    result = subprocess.run(
                        ["bash", str(path), *args],
                        env={**os.environ, "HOME": str(home), "CODEX_HOME": str(home / ".codex"),
                             "PATH": str(bin_dir) + os.pathsep + os.environ["PATH"]},
                        capture_output=True, text=True, timeout=10,
                    )
                    if args in INVALID:
                        self.assertEqual(result.returncode, 2, result)
                        self.assertEqual(result.stdout, "")
                        self.assertFalse((home / "helper-ran").exists())
                        self.assertEqual(result.stderr, f"Usage: bash scripts/{script} [--dry-run]\n")
                    else:
                        self.assertEqual(result.returncode, 0, result)
                    self.assertEqual(os.path.lexists(owned), bool(args))


if __name__ == "__main__":
    unittest.main()
