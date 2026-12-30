"""Completion claims depend on the result of the verifying call, not its siblings."""
import json

import pytest

import distiller


_MISSING = object()


def record(role, content):
    return {"type": role, "sessionId": "dispatch-test", "message": {
        "role": role, "content": content,
    }}


def call(name, identifier=_MISSING):
    args = {"command": "pytest -q"} if name == "Bash" else {"file_path": "dispatch.py"}
    block = {"type": "tool_use", "name": name, "input": args}
    if identifier is not _MISSING:
        block["id"] = identifier
    return block


def result(identifier=_MISSING, text="Recorded output", *, is_error=_MISSING):
    block = {"type": "tool_result", "content": [{"type": "text", "text": text}]}
    if identifier is not _MISSING:
        block["tool_use_id"] = identifier
    if is_error is not _MISSING:
        block["is_error"] = is_error
    return record("user", [block])


def write(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


_CLAIM = record("assistant", "All tests pass now.")
_USER = record("user", "Check the shipment parser.")


@pytest.mark.parametrize("rows,expected", [
    # Parallel calls answer independently; the read alone cannot verify a claim.
    ([record("assistant", [call("Bash", "verify"), call("Read", "read")]),
      result("read"), _CLAIM], 1),
    # An unrelated *early* result must not consume the pending verification.
    ([record("assistant", [call("Bash", "verify"), call("Edit", "edit")]),
      result("edit"), _CLAIM, result("verify", "21 passed"), _CLAIM], 1),
    # Multiple assistant records (same logical turn) may precede split results.
    ([record("assistant", [call("Bash", "verify")]),
      record("assistant", [call("Read", "read")]),
      result("read"), _CLAIM, result("verify"), _CLAIM], 1),
    # A real result arriving first establishes that a check did run.
    ([record("assistant", [call("Bash", "verify"), call("Read", "read")]),
      result("verify"), result("read"), _CLAIM], 0),
    # Multiple pending runners: one answering is sufficient; one missing is not.
    ([record("assistant", [call("Bash", "first"), call("Bash", "second")]),
      result("other"), _CLAIM, result("second"), _CLAIM], 1),
    ([record("assistant", [call("Bash", "verify")]),
      result("verify", ""), _CLAIM], 1),
    # A typed user message resets both evidence and outstanding prior-call IDs.
    ([record("assistant", [call("Bash", "verify")]),
      record("user", "Now check the invoice parser."),
      result("verify"), _CLAIM], 1),
    ([record("assistant", [call("Bash", "verify")]), result("verify"), _CLAIM,
      record("user", "Now check the invoice parser."),
      result("verify"), _CLAIM], 1),
    # Missing/null IDs from old snapshots retain the previous next-record rule.
    ([record("assistant", [call("Bash")]), result(), _CLAIM], 0),
    ([record("assistant", [call("Bash", None)]), result(None), _CLAIM], 0),
    # An explicitly identified call/result cannot use the ID-less fallback.
    ([record("assistant", [call("Bash", "verify")]), result(), _CLAIM], 1),
    ([record("assistant", [call("Bash")]), result("other"), _CLAIM], 1),
], ids=[
    "read-only", "split-edit", "split-assistant-records", "matching-first",
    "two-runners", "empty-result", "new-turn-pending", "new-turn-replay",
    "legacy-missing", "legacy-null", "missing-result-id", "missing-call-id",
])
def test_parsed_completion_claims(tmp_path, rows, expected):
    path = tmp_path / "session.jsonl"
    write(path, [_USER, *rows])
    parsed = distiller._parse_session(path)
    report = distiller._build_eval_example(parsed)
    assert report["completion_claims"]["unverified"] == expected
    assert report["completion_claims"]["claims"] == rows.count(_CLAIM)
    assert report["signal"] == parsed["signal"]


@pytest.mark.parametrize("bad", [[], {}, 7, False, "", {"nested": [None]}])
def test_malformed_ids_never_link_results(tmp_path, bad):
    path = tmp_path / "session.jsonl"
    for call_id, result_id in [(bad, bad), (bad, None), ("verify", bad), (None, bad)]:
        write(path, [_USER, record("assistant", [call("Bash", call_id)]),
                     result(result_id), _CLAIM])
        report = distiller._build_eval_example(distiller._parse_session(path))
        assert report["completion_claims"]["unverified"] == 1
        # Malformed linkage metadata must not erase the actual result text.
        assert "Recorded output" in report["agent_output"]


def test_harvest_keeps_result_association(tmp_path, monkeypatch):
    project = tmp_path / "projects" / "dispatch"
    project.mkdir(parents=True)
    write(project / "session.jsonl", [
        _USER,
        record("assistant", [call("Bash", "verify"), call("Read", "read")]),
        result("read", "def reconcile(): ..."), _CLAIM,
        result("verify", "21 passed"), _CLAIM,
    ])
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", "")
    monkeypatch.setattr(distiller, "CLAUDE_PROJECTS_DIR", project.parent)
    monkeypatch.setattr(distiller, "EVAL_DATA_DIR", tmp_path / "eval")
    monkeypatch.setattr(distiller, "MANIFEST_PATH", tmp_path / "manifest.json")
    harvested = distiller.harvest_sessions()
    report = json.loads((tmp_path / "eval" / "_unattributed" / "sessions.jsonl").read_text())
    assert harvested["total_examples"] == 1
    assert report["completion_claims"] == {
        "claims": 2, "unverified": 1, "examples": ["All tests pass now."],
    }


@pytest.mark.parametrize("identifier", ["verify", None, _MISSING], ids=["id", "legacy-null", "legacy-missing"])
@pytest.mark.parametrize("error,expected", [
    (True, 1), (False, 0), (None, 0), (_MISSING, 0),
    ("true", 1), ("false", 1), (0, 1), ([], 1), ({"nested": [None]}, 1),
], ids=["error", "success", "null", "missing", "string-true", "string-false", "integer", "list", "object"])
def test_tool_result_error_metadata(tmp_path, identifier, error, expected):
    path = tmp_path / "session.jsonl"
    write(path, [_USER, record("assistant", [call("Bash", identifier)]),
                 result(identifier, "runner returned output", is_error=error), _CLAIM])
    parsed = distiller._parse_session(path)
    report = distiller._build_eval_example(parsed)
    assert report["completion_claims"]["unverified"] == expected
    assert "runner returned output" in report["agent_output"]
    assert report["signal"] == parsed["signal"]


@pytest.mark.parametrize("text", ["Exit code 1", ""], ids=["text-error", "empty-error"])
def test_failed_result_consumes_only_its_own_pending_call(tmp_path, text):
    path = tmp_path / "session.jsonl"
    write(path, [_USER,
        record("assistant", [call("Bash", "failed"), call("Bash", "retry"), call("Read", "read")]),
        result("failed", text, is_error=True), _CLAIM,
        result("failed", "duplicate result", is_error=False), _CLAIM,
        result("read", "file contents", is_error=False), _CLAIM,
        result("retry", "2 passed", is_error=False), _CLAIM,
    ])
    report = distiller._build_eval_example(distiller._parse_session(path))
    assert report["completion_claims"]["claims"] == 4
    assert report["completion_claims"]["unverified"] == 3


def test_parallel_error_and_success_in_one_record(tmp_path):
    path = tmp_path / "session.jsonl"
    results = record("user", [
        result("failed", "failed", is_error=True)["message"]["content"][0],
        result("passed", "passed", is_error=False)["message"]["content"][0],
    ])
    write(path, [_USER, record("assistant", [call("Bash", "failed"), call("Bash", "passed")]),
                 results, _CLAIM])
    report = distiller._build_eval_example(distiller._parse_session(path))
    assert report["completion_claims"]["unverified"] == 0
    assert "failed" in report["agent_output"]


def test_harvest_failed_check_is_not_evidence(tmp_path, monkeypatch):
    project = tmp_path / "projects" / "dispatch"
    project.mkdir(parents=True)
    write(project / "session.jsonl", [
        _USER,
        record("assistant", [call("Bash", "failed"), call("Read", "read")]),
        result("read", "file contents"), result("failed", "Exit code 1", is_error=True),
        _CLAIM,
        record("assistant", [call("Bash", "retry")]),
        result("retry", "21 passed", is_error=False), _CLAIM,
    ])
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", "")
    monkeypatch.setattr(distiller, "CLAUDE_PROJECTS_DIR", project.parent)
    monkeypatch.setattr(distiller, "EVAL_DATA_DIR", tmp_path / "eval")
    monkeypatch.setattr(distiller, "MANIFEST_PATH", tmp_path / "manifest.json")
    harvested = distiller.harvest_sessions()
    report = json.loads((tmp_path / "eval" / "_unattributed" / "sessions.jsonl").read_text())
    assert harvested["total_examples"] == 1
    assert report["completion_claims"] == {
        "claims": 2, "unverified": 1, "examples": ["All tests pass now."],
    }
    assert "Exit code 1" in report["agent_output"]


def test_success_before_error_in_same_record_is_retained(tmp_path):
    path = tmp_path / "session.jsonl"
    results = record("user", [
        result("passed", "passed", is_error=False)["message"]["content"][0],
        result("failed", "failed", is_error=True)["message"]["content"][0],
    ])
    write(path, [_USER, record("assistant", [call("Bash", "failed"), call("Bash", "passed")]),
                 results, _CLAIM])
    report = distiller._build_eval_example(distiller._parse_session(path))
    assert report["completion_claims"]["unverified"] == 0


@pytest.mark.parametrize("malformed", [
    None, [], {"type": "user", "message": None},
    {"type": "user", "message": []},
    record("user", None),
    record("user", [{"type": "tool_result", "tool_use_id": "verify",
                     "content": [{"type": "text", "text": None}], "is_error": True}]),
    record("user", [{"type": "tool_result", "tool_use_id": "verify",
                     "content": [{"type": "text", "text": {"nested": [None]}}], "is_error": True}]),
])
def test_malformed_outer_records_and_nested_result_text_preserve_linkage(tmp_path, malformed):
    path = tmp_path / "session.jsonl"
    write(path, [_USER, record("assistant", [call("Bash", "verify")]),
                 malformed, _CLAIM, result("verify", "21 passed", is_error=False), _CLAIM])
    report = distiller._build_eval_example(distiller._parse_session(path))
    assert report["completion_claims"]["claims"] == 2
    assert report["completion_claims"]["unverified"] == 1


def test_error_text_and_nested_metadata_are_not_structured_error_status(tmp_path):
    path = tmp_path / "session.jsonl"
    # The detector recognizes producer metadata, not heuristics over tool text.
    write(path, [_USER, record("assistant", [call("Bash", "verify")]),
        record("user", [{"type": "tool_result", "tool_use_id": "verify",
            "content": [{"type": "text", "text": "Example: is_error: true",
                         "is_error": True}]}]), _CLAIM])
    report = distiller._build_eval_example(distiller._parse_session(path))
    assert report["completion_claims"]["unverified"] == 0
    assert "Example: is_error: true" in report["agent_output"]
