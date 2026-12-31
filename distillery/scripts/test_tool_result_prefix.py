"""Bounded tool-result text materialization must retain parse/harvest output."""

import json
from pathlib import Path

import pytest

import distiller


def text(value):
    return {"type": "text", "text": value}


def record(role, content):
    return {"type": role, "sessionId": "inventory", "message": {
        "role": role, "content": content,
    }}


def result(blocks):
    return record("user", [{
        "type": "tool_result", "tool_use_id": "check-1", "content": blocks,
    }])


@pytest.fixture
def trace(tmp_path, monkeypatch):
    project = tmp_path / "projects" / "inventory"
    project.mkdir(parents=True)
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    monkeypatch.setattr(distiller, "CLAUDE_PROJECTS_DIR", project.parent)
    monkeypatch.setattr(distiller, "EVAL_DATA_DIR", tmp_path / "eval")
    monkeypatch.setattr(distiller, "MANIFEST_PATH", tmp_path / "missing.json")
    return project / "trace.jsonl"


def read(trace, rows, reader):
    trace.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    if reader == "parse":
        return distiller._parse_session(trace)
    summary = distiller.harvest_sessions()
    assert summary["total_examples"] == 1
    return summary, json.loads(Path(summary["skills"]["_unattributed"]["path"]).read_text())


def conversation(blocks):
    return [
        record("user", "Compare the inventory reports."),
        record("assistant", [{"type": "tool_use", "name": "Bash", "id": "check-1",
                              "input": {"command": "pytest -q"}}]),
        result(blocks),
        record("assistant", "Tests pass."),
        record("user", "Looks good."),
    ]


@pytest.mark.parametrize("reader", ["parse", "harvest"])
@pytest.mark.parametrize("blocks", [
    [],
    [None, {"type": "image"}, [], text(""), text("first"), text(""), text("last")],
    [text("a" * 1999), text("b"), text("z" * 4000)],
    [text("a" * 2000), text("b")],
    [text("a" * 2001), text("b")],
    [text(""), text("a" * 1998), text(""), text("c")],
    [text("é" * 998), text("箱" * 1000), text("🙂" * 1001)],
    [{"type": "text"}, text("a"), text(""), text("b")],
    [text(" " * 1999), text(" "), text("visible after truncation")],
    [text("test output\n" * 10000), text("another chunk\n" * 10000)],
])
def test_prefix_matches_full_join(trace, reader, blocks):
    # The legacy reader joined every string with a single space, then kept
    # 2,000 characters (not bytes), including separators and empty blocks.
    expected = " ".join(
        block.get("text", "") for block in blocks
        if isinstance(block, dict) and block.get("type") == "text"
    )[:2000]
    rows = conversation(blocks)
    actual = read(trace, rows, reader)
    # Compare the actual reader to a raw tool-result string whose text is
    # already truncated. The remainder of the report must match too.
    rows[2] = result(expected)
    assert actual == read(trace, rows, reader)


@pytest.mark.parametrize("reader", ["parse", "harvest"])
@pytest.mark.parametrize("bad", [None, 0, True, [], {}, ["nested"], {"text": "nested"}])
@pytest.mark.parametrize("before", ["short", "a" * 2000, "箱" * 4000],
                         ids=["short", "exact-budget", "unicode-over-budget"])
def test_malformed_following_block_still_skips_entire_record(trace, reader, bad, before):
    rows = conversation([text("valid result")])
    clean = read(trace, rows, reader)
    malformed = result([text(before), text(bad), text("ignored after malformed")])
    # Include a valid sibling text block outside the malformed result. It
    # must not leak into the report when the enclosing record is skipped.
    malformed["message"]["content"].append(text("This was a wrong result."))
    assert read(trace, [*rows[:2], malformed, *rows[2:]], reader) == clean


def test_join_prefix_does_not_materialize_all_text():
    import tracemalloc

    blocks = [text("inventory log " * 20000) for _ in range(8)]
    tracemalloc.start()
    try:
        prefix = distiller._join_session_text(blocks, " ", 2000)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()

    assert prefix == blocks[0]["text"][:2000]
    assert peak < 128 * 1024, f"peak joined-text allocation: {peak}"


@pytest.mark.parametrize("reader", ["parse", "harvest"])
@pytest.mark.parametrize("bad", [None, 0, 42, False, True, {}, {"text": "21 passed"},
                                 {"nested": [None]}])
@pytest.mark.parametrize("level", ["message-content", "result-content",
                                   "message-text", "result-text"])
def test_nontext_content_skips_record_without_verifying_claim(trace, reader, bad, level):
    rows = conversation("21 passed")
    # An empty user result cannot establish verification. Remove it from the
    # reference trace so malformed content cannot inflate the turn count either.
    clean_rows = [*rows[:2], rows[3], rows[2], rows[3], rows[4]]
    clean = read(trace, clean_rows, reader)
    if level == "message-content":
        malformed = record("user", bad)
    elif level == "result-content":
        malformed = result(bad)
        malformed["message"]["content"].insert(0, text("This was a wrong result."))
    elif level == "message-text":
        malformed = record("user", [text("This was a wrong result."), text(bad)])
    else:
        malformed = result([text("21 passed"), text(bad)])
        malformed["message"]["content"].append(text("This was a wrong result."))
    malformed["sessionId"] = "malformed-session"
    actual = read(trace, [malformed, *clean_rows[:2], malformed, *clean_rows[2:]], reader)
    assert actual == clean
    if reader == "harvest":
        assert actual[1]["completion_claims"] == {
            "claims": 2, "unverified": 1, "examples": ["Tests pass."],
        }


@pytest.mark.parametrize("reader", ["parse", "harvest"])
def test_missing_content_remains_empty_legacy_record(trace, reader):
    rows = conversation("")
    del rows[2]["message"]["content"][0]["content"]
    missing_result = read(trace, rows, reader)
    rows[2]["message"]["content"][0]["content"] = ""
    assert read(trace, rows, reader) == missing_result

    rows[2] = record("user", "")
    empty_message = read(trace, rows, reader)
    del rows[2]["message"]["content"]
    assert read(trace, rows, reader) == empty_message


@pytest.mark.parametrize("bad", [None, 0, False, {}, {"nested": [None]}])
@pytest.mark.parametrize("identifier", ["check-1", None])
def test_scalar_result_cannot_supply_completion_evidence(trace, bad, identifier):
    rows = conversation("21 passed")
    rows[1]["message"]["content"][0]["id"] = identifier
    rows[2]["message"]["content"][0]["tool_use_id"] = identifier
    malformed = result(bad)
    malformed["message"]["content"][0]["tool_use_id"] = identifier
    # No typed sibling here: a stringified scalar used to substantiate the
    # claim through either exact-ID linkage or the legacy next-record path.
    clean = [*rows[:2], rows[3], rows[4]]
    expected = read(trace, clean, "harvest")
    assert expected[1]["completion_claims"]["unverified"] == 1
    assert read(trace, [*rows[:2], malformed, *rows[3:]], "harvest") == expected
