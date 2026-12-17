"""Subprocess checks for the harvest-sessions exit status."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


SCRIPT = Path(__file__).with_name("distiller.py")


@pytest.mark.parametrize("have_projects", [False, True], ids=["missing", "empty"])
def test_harvest_exit_status(tmp_path, have_projects):
    # Use a disposable script location as well as HOME: output is anchored
    # to the script checkout, not to cwd or the Claude profile.
    script = tmp_path / "distillery" / "scripts" / SCRIPT.name
    script.parent.mkdir(parents=True)
    script.write_bytes(SCRIPT.read_bytes())
    script.with_name("markdown_links.py").write_bytes(SCRIPT.with_name("markdown_links.py").read_bytes())
    projects = tmp_path / "home" / ".claude" / "projects"
    if have_projects:
        projects.mkdir(parents=True)
    env = {**os.environ, "HOME": str(tmp_path / "home"), "USERPROFILE": str(tmp_path / "home")}
    env.pop("CLAUDE_CONFIG_DIR", None)
    result = subprocess.run(
        [sys.executable, str(script), "harvest-sessions"], env=env,
        capture_output=True, text=True, check=False,
    )

    assert result.stdout, result.stderr
    report = json.loads(result.stdout)
    if have_projects:
        assert result.returncode == 0, result.stderr
        assert report["total_examples"] == 0
        assert report["skills"] == {}
    else:
        assert report == {"error": "no projects directory"}
        assert str(projects) in result.stderr
        assert result.returncode == 1
        assert not (script.parent.parent / ".eval-data").exists()
