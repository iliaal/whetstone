"""Malformed trace metadata must not discard neighbouring valid work."""
import json
from pathlib import Path

import pytest

import distiller


def record(role, content, **message):
    return {
        "type": role,
        "sessionId": "inventory",
        "message": {"role": role, "content": content, **message},
    }


def call(name="Read"):
    return {"type": "tool_use", "name": name, "input": {"file_path": "inventory.py"}}


@pytest.fixture
def trace(tmp_path, monkeypatch):
    project = tmp_path / "projects" / "inventory"
    project.mkdir(parents=True)
    trace = project / "trace.jsonl"
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    monkeypatch.setattr(distiller, "CLAUDE_PROJECTS_DIR", project.parent)
    monkeypatch.setattr(distiller, "EVAL_DATA_DIR", tmp_path / "eval")
    monkeypatch.setattr(distiller, "MANIFEST_PATH", tmp_path / "missing.json")
    return trace


def read(trace, rows, reader):
    trace.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    if reader == "parse":
        return distiller._parse_session(trace)
    summary = distiller.harvest_sessions()
    assert summary["total_examples"] == 1
    return summary, Path(summary["skills"]["_unattributed"]["path"]).read_bytes()


@pytest.mark.parametrize("reader", ["parse", "harvest"])
@pytest.mark.parametrize("field", ["model", "id", "tool-name"])
@pytest.mark.parametrize("value", [17, True, ["bad"], {"bad": 1}, 0, [], {}])
def test_malformed_metadata_skips_only_the_bad_record(trace, reader, field, value):
    rows = [
        record("user", "Compare the inventory reports."),
        record("assistant", [call()], model="claude-opus-4-8", id="msg-1"),
        record("user", "Thanks, include the per-region totals."),
    ]
    clean = read(trace, rows, reader)
    bad = record("assistant", [
        {"type": "text", "text": "Tests pass."}, call(),
    ], model="claude-opus-4-8", id="bad-turn")
    bad["sessionId"] = "bad-session"
    if field == "tool-name":
        bad["message"]["content"].append(call(value))
    else:
        bad["message"][field] = value

    # A malformed record must not take the initial session ID, and skipping
    # one in the middle must not lose valid work before or after it.
    assert read(trace, [bad, rows[0], rows[1], bad, rows[2]], reader) == clean


@pytest.mark.parametrize("reader", ["parse", "harvest"])
def test_null_tool_name_skips_record(trace, reader):
    rows = [
        record("user", "Compare inventory."),
        record("assistant", [call()]),
        record("user", "Thanks for comparing."),
    ]
    clean = read(trace, rows, reader)
    bad = record("assistant", [call(), call(None)])
    assert read(trace, [rows[0], bad, *rows[1:]], reader) == clean


@pytest.mark.parametrize("reader", ["parse", "harvest"])
def test_missing_and_null_optional_assistant_metadata_remain_valid(trace, reader):
    missing_name = call()
    del missing_name["name"]
    rows = [
        record("user", "Compare the inventory reports."),
        record("assistant", [call(), missing_name]),
        record("user", "Thanks for comparing."),
    ]
    missing = read(trace, rows, reader)
    rows[1]["message"].update(model=None, id=None)
    assert read(trace, rows, reader) == missing
