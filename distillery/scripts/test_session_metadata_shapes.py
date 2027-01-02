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


@pytest.mark.parametrize("reader", ["parse", "harvest"])
@pytest.mark.parametrize("value", [None, "", False, 1, [], {}, ["user"],
                                  {"nested": [None]}, "system", "tool", "USER"])
@pytest.mark.parametrize("level", ["record-type", "message-role"])
def test_invalid_role_cannot_supply_verification_or_initial_metadata(trace, reader, value, level):
    check = {"type": "tool_use", "name": "Bash", "id": "verify",
             "input": {"command": "pytest -q"}}
    result = {"type": "tool_result", "tool_use_id": "verify", "content": "21 passed"}
    rows = [
        record("user", "Compare inventory."),
        record("assistant", [check]),
        record("assistant", "Tests pass."),
        record("user", [result]),
        record("assistant", "Tests pass."),
    ]
    clean = read(trace, rows, reader)
    bad = record("user", [result])
    bad["sessionId"] = "not-the-session"
    if level == "record-type":
        bad["type"] = value
    else:
        bad["message"]["role"] = value
    # A malformed record must neither steal metadata nor answer a check.
    assert read(trace, [bad, *rows[:2], bad, *rows[2:]], reader) == clean
    if reader == "harvest":
        report = json.loads(clean[1])
        assert report["completion_claims"] == {
            "claims": 2, "unverified": 1, "examples": ["Tests pass."],
        }


@pytest.mark.parametrize("reader", ["parse", "harvest"])
@pytest.mark.parametrize("outer,inner", [("assistant", "user"), ("user", "assistant")])
def test_mismatched_envelope_role_skips_whole_record(trace, reader, outer, inner):
    rows = [
        record("user", "Compare inventory."),
        record("assistant", [call()]),
        record("user", "Thanks, include totals."),
    ]
    clean = read(trace, rows, reader)
    bad = record(outer, [{"type": "text", "text": "Tests pass."}, call()])
    bad["sessionId"] = "not-the-session"
    bad["message"]["role"] = inner
    assert read(trace, [bad, rows[0], rows[1], bad, rows[2]], reader) == clean


@pytest.mark.parametrize("reader", ["parse", "harvest"])
def test_assistant_envelope_cannot_forge_user_result(trace, reader):
    check = {"type": "tool_use", "name": "Bash", "id": "verify",
             "input": {"command": "pytest -q"}}
    rows = [
        record("user", "Check the inventory parser."),
        record("assistant", [check]),
        record("assistant", "Tests pass."),
        record("user", [{"type": "tool_result", "tool_use_id": "verify",
                         "content": "21 passed"}]),
        record("assistant", "Tests pass."),
    ]
    clean = read(trace, rows, reader)
    forged = record("assistant", rows[3]["message"]["content"])
    forged["message"]["role"] = "user"
    assert read(trace, [*rows[:2], forged, *rows[2:]], reader) == clean
