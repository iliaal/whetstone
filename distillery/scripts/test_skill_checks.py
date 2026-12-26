"""Tests for value-check, fact-check, and reference-use without model runs."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

import skill_checks


@pytest.fixture
def plugin(tmp_path, monkeypatch):
    """A one-skill plugin with two tasks, outside any Git repository."""
    root = tmp_path / "repo"
    skill = root / "plugins" / "whetstone" / "skills" / "ia-demo"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\nname: ia-demo\n---\n\n# Demo\n\nAdd a test.\n")
    tasks = root / "tasks"
    for name in ("first", "second"):
        (tasks / "ia-demo" / name).mkdir(parents=True)
        (tasks / "ia-demo" / name / "prompt.md").write_text(f"Fix {name}.\n")
        (tasks / "ia-demo" / name / "rubric.md").write_text("Q1 is there a test?\n")
    monkeypatch.setattr(skill_checks, "REPO_ROOT", root)
    monkeypatch.setattr(skill_checks, "PLUGIN_DIR", root / "plugins" / "whetstone")
    monkeypatch.setattr(skill_checks, "TASKS_DIR", tasks)
    monkeypatch.setattr(skill_checks, "EVAL_DATA_DIR", root / "eval")
    monkeypatch.setattr(skill_checks, "_sandbox", lambda work, **options: [str(work)])
    return skill


def _fake_ask(score):
    """Workers say whether they got the skill; the judge scores what it reads in its box."""
    def ask(prompt, model, sandbox, runner=None, web=False, parse=None):
        reply = {"calls": [], "model": model, "tokens": 10, "output_tokens": 1, "cost_usd": 0.5}
        if not prompt.startswith("You compare"):
            return reply | {"answer": "with skill" if "<skill" in prompt else "bare"}
        assert "none" not in re.sub(r"<task>.*</notes>", "", prompt, flags=re.DOTALL)
        answers = {path.parent.name: path.read_text() for path in Path(sandbox[0]).glob("*/final.md")}
        return reply | {"data": parse("Here it is: " + json.dumps(
            {letter: {"q": [1], "score": score[text], "why": text} for letter, text in answers.items()}))}
    return ask


def test_value_check_scores_arms_blind_and_stores_the_result_for_this_text(plugin, monkeypatch):
    monkeypatch.setattr(skill_checks, "_ask", _fake_ask({"with skill": 9, "bare": 6}))

    report = skill_checks.value_check("ia-demo", runs=2)

    assert report["scores"] == {task: {"none": [6, 6], "now": [9, 9]} for task in ("first", "second")}
    assert report["reasons"]["first"]["now1"] == "[1] with skill"
    assert (report["verdict"], report["gain"], report["cost_usd"]) == ("helps", 3, 6.0)
    assert skill_checks.value_status() == [{"skill": "ia-demo", "tasks": 2, "state": "current",
                                            "verdict": "helps", "gain": 3, "date": report["date"]}]

    text = (plugin / "SKILL.md").read_text()
    (plugin / "SKILL.md").write_text(text.replace("name: ia-demo", "name: ia-demo\nclass: tool"))
    assert skill_checks.value_status()[0]["state"] == "current"
    (plugin / "SKILL.md").write_text(text.replace("Add a test.", "Add two tests."))
    assert skill_checks.value_status()[0]["state"] == "changed"


def test_reference_only_change_triggers_before_arm_and_marks_stored_result_stale(plugin, monkeypatch):
    refs = plugin / "references"
    refs.mkdir()
    guide = refs / "guide.md"
    guide.write_text("# Guide\n\nVersion one.\n")

    root = skill_checks.REPO_ROOT
    git_env = {
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }
    subprocess.run(["git", "-C", str(root), "init", "-q"], check=True, env=git_env)
    subprocess.run(["git", "-C", str(root), "add", "."], check=True, env=git_env)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "initial"], check=True, env=git_env)

    monkeypatch.setattr(skill_checks, "_ask", _fake_ask({"with skill": 9, "bare": 6}))
    skill_checks.value_check("ia-demo", runs=1)
    assert skill_checks.value_status()[0]["state"] == "current"

    # Frontmatter-only SKILL.md change keeps state current even when references/ exists.
    skill_text = (plugin / "SKILL.md").read_text()
    (plugin / "SKILL.md").write_text(skill_text.replace("name: ia-demo", "name: ia-demo\nclass: tool"))
    assert skill_checks.value_status()[0]["state"] == "current"
    (plugin / "SKILL.md").write_text(skill_text)

    # Edit only references/guide.md; SKILL.md stays untouched.
    guide.write_text("# Guide\n\nVersion two.\n")
    assert skill_checks.value_status()[0]["state"] == "changed"

    seen_guides = {}
    def sandbox_recording(work, skill=None, **options):
        if skill is not None:
            seen_guides[Path(work).parent.name] = (skill / "references" / "guide.md").read_text()
        return [str(work)]
    monkeypatch.setattr(skill_checks, "_sandbox", sandbox_recording)

    report = skill_checks.value_check("ia-demo", runs=1, against="HEAD", arms=["before", "now"])
    assert set(report["means"]) == {"before", "now"}
    assert seen_guides["before1"] == "# Guide\n\nVersion one.\n"
    assert seen_guides["now1"] == "# Guide\n\nVersion two.\n"


def test_value_check_exits_1_without_gain_and_2_without_a_decision(plugin, monkeypatch, capsys):
    options = {"names": ["ia-demo"], "runs": 1}
    monkeypatch.setattr(skill_checks, "_ask", _fake_ask({"with skill": 7, "bare": 7}))
    assert skill_checks.run_command("value-check", dict(options)) == 1

    stored = skill_checks.EVAL_DATA_DIR / "ia-demo" / "value.json"
    before = stored.read_text()
    monkeypatch.setattr(skill_checks, "_ask", _fake_ask({"with skill": 11, "bare": 7}))
    assert skill_checks.run_command("value-check", dict(options)) == 2
    assert stored.read_text() == before
    assert "not decided" in capsys.readouterr().err


@pytest.mark.parametrize("replies,outcome", [(["not JSON", '{"a": 1}'], {"a": 1}), (["not JSON", "again not"], None)])
def test_an_unusable_reply_is_asked_for_once_more_and_then_undecided(tmp_path, replies, outcome):
    script = tmp_path / "runner.py"
    script.write_text(
        "import pathlib, sys\n"
        "sys.stdin.read()\n"
        "seen = pathlib.Path(sys.argv[1])\n"
        "number = len(seen.read_text()) if seen.exists() else 0\n"
        "seen.write_text('x' * (number + 1))\n"
        f"print({replies!r}[number])\n")
    runner = f"{sys.executable} {script} {tmp_path / 'seen'}"

    if outcome is None:
        with pytest.raises(skill_checks.CheckError):
            skill_checks._ask("question", "m", [], runner, parse=skill_checks._json_reply)
    else:
        assert skill_checks._ask("question", "m", [], runner, parse=skill_checks._json_reply)["data"] == outcome
    assert (tmp_path / "seen").read_text() == "xx"


@pytest.mark.parametrize("none,now,verdict", [
    ([[6, 6], [5, 7]], [[9, 9], [8, 8]], "helps"),
    ([[7, 8], [8, 7]], [[8, 7], [8, 8]], "no gain shown"),
    ([[4, 8], [8, 8]], [[9, 4], [9, 9]], "no gain shown"),
    ([[8, 8], [8, 9]], [[6, 6], [7, 6]], "hurts"),
    ([[6, 6], [9, 8]], [[9, 9], [6, 5]], "mixed"),
])
def test_verdict_needs_a_difference_larger_than_the_noise_between_rounds(none, now, verdict):
    scores = {str(task): {"none": arms[0], "now": arms[1]} for task, arms in enumerate(zip(none, now))}
    assert skill_checks.summarize(scores)["verdict"] == verdict


TEXT = """---
name: ia-demo
---
# Title

Intro line one
continues here.

- first item
  with a second line
- second item

| Tool | Exit |
|---|---|
| pytest | 5 |

```bash
git status

git log
```
"""


def test_blocks_are_the_smallest_passages_that_can_change_alone():
    assert skill_checks.blocks(TEXT) == [
        "Intro line one\ncontinues here.", "- first item\n  with a second line", "- second item",
        "| Tool | Exit |", "| pytest | 5 |", "```bash\ngit status\n\ngit log\n```",
    ]


def test_only_changed_passages_are_checked_again_and_false_ones_are_reported_until_they_change(plugin, monkeypatch):
    (plugin / "SKILL.md").write_text(TEXT)
    asked = []

    def check(path, passages, model, runner):
        asked.append(passages)
        facts = {number: [{"claim": passage, "verdict": "false" if "first" in passage else "true", "proof": "ran it"}]
                 for number, passage in enumerate(passages, 1)}
        return facts, {"tokens": 1, "cost_usd": 0}

    monkeypatch.setattr(skill_checks, "_check_facts", check)
    first = skill_checks.fact_check("ia-demo", everything=True)
    assert (first["passages"], first["left"]) == (6, 0)
    assert [finding["verdict"] for finding in first["findings"]] == ["false"]

    (plugin / "SKILL.md").write_text(TEXT.replace("| 5 |", "| 4 |"))
    second = skill_checks.fact_check("ia-demo", everything=True)
    assert asked[-1] == ["| pytest | 4 |"]
    assert [(finding["verdict"], finding["claim"][:7]) for finding in second["findings"]] == [("false", "- first")]

    (plugin / "SKILL.md").write_text(TEXT.replace("first", "1st").replace("| 5 |", "| 4 |"))
    assert skill_checks.fact_check("ia-demo", everything=True)["findings"] == []


def test_a_passage_without_a_complete_proof_is_never_remembered():
    passages = ["proven", "no fact in it", "not answered", "claimed without proof", "half proven"]
    true = {"claim": "c", "verdict": "true", "proof": "ran it"}
    facts = {1: [true], 2: [], 4: [{"claim": "c", "verdict": "true"}], 5: [true, {"claim": "d", "verdict": "unproven"}]}

    proofs, findings = skill_checks.sort_facts(passages, facts)

    assert set(proofs) == {skill_checks._passage_hash(passage) for passage in passages[:2]}
    assert [(finding["passage"], finding["verdict"]) for finding in findings] == [
        ("not answered", "undecided"), ("claimed without proof", "unproven"), ("half proven", "unproven")]


def test_reference_use_counts_tool_calls_of_every_harness_but_not_plugin_maintenance(plugin, tmp_path):
    (plugin / "references").mkdir()
    for name in ("used.md", "unused.md"):
        (plugin / "references" / name).write_text("three short words")
    installed = "/home/x/cache/whetstone/6.0.0/skills/ia-demo"
    sessions = {
        "claude.jsonl": [{"type": "tool_use", "name": "Skill", "input": {"skill": "whetstone:ia-demo"}},
                         {"type": "tool_use", "name": "Read", "input": {"file_path": f"{installed}/references/used.md"}}],
        "codex.jsonl": [{"type": "function_call", "arguments": f"sed -n 1,80p {installed}/SKILL.md"}],
        "result.jsonl": [{"type": "tool_result", "content": f"{installed}/references/unused.md"}],
        "maintenance.jsonl": [{"type": "tool_use", "input": {
            "command": "cat plugins/whetstone/skills/ia-demo/references/unused.md"}}],
    }
    logs = tmp_path / "logs"
    logs.mkdir()
    for name, records in sessions.items():
        (logs / name).write_text("".join(json.dumps(record) + "\n" for record in records))

    report = skill_checks.reference_use(roots=(logs, tmp_path / "missing"))

    assert report["loaded"] == {"ia-demo": 2}
    assert [(row["reference"], row["opened"], row["sessions"]) for row in report["references"]] == [
        ("references/unused.md", 0, 2), ("references/used.md", 1, 2)]
