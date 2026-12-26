"""Negative-history diagnosis keeps prompt ordering without retaining a corpus."""

import json
import re
import weakref
from unittest.mock import Mock

import pytest

import distiller


@pytest.fixture
def history(tmp_path, monkeypatch):
    name = "widget-skill"
    skill = tmp_path / "SKILL.md"
    skill.write_text("---\nname: widget-skill\ndescription: Widget calibration\n---\n",
                     encoding="utf-8")
    folder = tmp_path / "eval" / name
    folder.mkdir(parents=True)
    monkeypatch.setattr(distiller, "_find_skill_path", lambda _: skill)
    monkeypatch.setattr(distiller, "EVAL_DATA_DIR", folder.parent)
    monkeypatch.setattr(distiller, "_load_skill_manifest", lambda: {
        "skills": {name: {"content_changed": "2.0.0", "pattern_changed": "3.0.0"}},
        "model_baseline_prefixes": ["current-"],
    })
    return name, folder / "sessions.jsonl"


def row(index, relevant=False):
    return {
        "session_id": f"case-{index:04}",
        "task_input": "widget calibration" if relevant else "unrelated invoices",
        "agent_output": f"result {index}",
        "signal": "negative", "skill_version": "2.0.0", "model_id": "current-1",
    }


@pytest.mark.parametrize("relevant_ids", [(), (7,), (7, 9), (7, 9, 11), (7, 9, 11, 13)])
@pytest.mark.parametrize("limit", [1, 2, 4, 20])
def test_diagnosis_sample_and_counts(history, monkeypatch, relevant_ids, limit):
    name, path = history
    rows = [row(i, i in relevant_ids) for i in range(16)]
    # Valid but stale, a positive record, and a malformed nested prompt field
    # must not affect counters or the late relevant threshold.
    rows.insert(2, {**row(80, True), "skill_version": "1.0.0"})
    rows.insert(4, {**row(81, True), "signal": "positive"})
    rows.insert(6, {**row(82, True), "task_input": {"nested": [None]}})
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    emitted = distiller.diagnose_emit_prompt(name, max_examples=limit)
    expected = list(relevant_ids if len(relevant_ids) >= 3 else range(16))[:limit]
    assert re.findall(r"session: case-(\d+)", emitted["prompt"]) == [
        f"{i:04}" for i in expected
    ]
    assert emitted["meta"] == {
        "negative_count": 16, "relevant_negatives": len(relevant_ids),
        "analyzed": len(expected),
    }
    response = '{"summary":"fixture","findings":[]}'
    judge = Mock(return_value={"status": "ok", "response": response})
    monkeypatch.setattr(distiller, "_claude_cli_request", judge)
    direct = distiller.diagnose_negatives(name, max_examples=limit)
    judge.assert_called_once()
    assert judge.call_args.args[0] == emitted["prompt"]
    assert direct == distiller.diagnose_format_result(name, response, max_examples=limit)
    assert {key: direct[key] for key in emitted["meta"]} == emitted["meta"]


class TrackedRow(dict):
    pass


@pytest.mark.parametrize("entrypoint", ["diagnose_emit_prompt", "diagnose_format_result",
                                         "diagnose_negatives"])
@pytest.mark.parametrize("relevant", [False, True])
def test_diagnosis_does_not_retain_unselected_rows(history, monkeypatch, entrypoint, relevant):
    name, path = history
    path.write_text("".join(json.dumps(row(i, relevant and i % 2 == 0)) + "\n"
                            for i in range(48)), encoding="utf-8")
    refs = []
    peak = 0
    loads = json.loads

    def tracked_loads(*args, **kwargs):
        nonlocal peak
        result = loads(*args, **kwargs)
        if isinstance(result, dict) and "agent_output" in result:
            result = TrackedRow(result)
            refs.append(weakref.ref(result))
            peak = max(peak, sum(ref() is not None for ref in refs))
        return result

    monkeypatch.setattr(distiller.json, "loads", tracked_loads)
    response = '{"summary":"fixture","findings":[]}'
    monkeypatch.setattr(distiller, "_claude_cli_request",
                        Mock(return_value={"status": "ok", "response": response}))
    kwargs = {"response_text": response} if entrypoint == "diagnose_format_result" else {}
    report = getattr(distiller, entrypoint)(name, max_examples=3, **kwargs)
    assert len(refs) == 48  # Counting still consumes the complete history.
    meta = report["meta"] if entrypoint == "diagnose_emit_prompt" else report
    assert meta["negative_count"] == 48
    assert meta["relevant_negatives"] == (24 if relevant else 0)
    assert meta["analyzed"] == 3
    # Two candidate pools of at most 3, plus the active and next decoded row.
    assert peak <= 8
