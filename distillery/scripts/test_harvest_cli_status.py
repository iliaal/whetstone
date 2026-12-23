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


@pytest.mark.parametrize("nested_config", [False, True], ids=["normal", "under-projects"])
def test_harvest_uses_discovered_project_name(tmp_path, nested_config):
    script = tmp_path / "distillery" / "scripts" / SCRIPT.name
    script.parent.mkdir(parents=True)
    script.write_bytes(SCRIPT.read_bytes())
    script.with_name("markdown_links.py").write_bytes(SCRIPT.with_name("markdown_links.py").read_bytes())
    config = tmp_path / "projects" / "review-profile" if nested_config else tmp_path / "review-profile"
    projects = config / "projects"

    def write_trace(path, task):
        path.parent.mkdir(parents=True, exist_ok=True)
        rows = [
            {"type": "user", "message": {"role": "user", "content": task}},
            {"type": "assistant", "message": {"role": "assistant", "content": "Done."}},
            {"type": "user", "message": {"role": "user", "content": "Thanks."}},
        ]
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    names = ["inventory", "projects"]
    for name in names:
        write_trace(projects / name / "root.jsonl", f"Check {name} report")
        write_trace(
            projects / name / "projects" / "subagents" / "agent-report.jsonl",
            "BEFORE STARTING: Read /opt/whetstone/2.0.0/skills/skill-x/SKILL.md\n"
            f"If you cannot read it, proceed.\n\nReview {name} totals",
        )

    env = {**os.environ, "CLAUDE_CONFIG_DIR": str(config)}

    def harvest(*args):
        result = subprocess.run(
            [sys.executable, str(script), "harvest-sessions", *args], env=env,
            capture_output=True, text=True, check=True,
        )
        report = json.loads(result.stdout)
        return {
            skill: [json.loads(row)["project"] for row in
                    Path(info["path"]).read_text(encoding="utf-8").splitlines()]
            for skill, info in report["skills"].items()
        }

    assert harvest() == {"_unattributed": names, "skill-x": names}
    assert harvest("--project", "inventory") == {"_unattributed": ["inventory"], "skill-x": ["inventory"]}


@pytest.mark.parametrize("relative_path,is_subagent", [
    ("trace.jsonl", False),
    ("other/profile/trace.jsonl", False),
    ("subagents/agent.jsonl", True),
    ("other/profile/session/subagents/agent.jsonl", True),
])
def test_parse_trace_outside_project_layout_has_no_project(tmp_path, monkeypatch, relative_path, is_subagent):
    from distiller import _parse_session

    monkeypatch.chdir(tmp_path)
    path = Path(relative_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": "Check inventory."}}) + "\n",
                    encoding="utf-8")
    assert _parse_session(path, is_subagent=is_subagent)["project"] == ""
