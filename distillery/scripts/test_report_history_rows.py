"""Historical rows that cannot contribute to aggregate reports are ignored."""

import json
import sys

import pytest

import distiller


@pytest.mark.parametrize("include_stale", [False, True])
@pytest.mark.parametrize("kind", ["misfires", "outcomes"])
def test_aggregate_reports_keep_valid_history_next_to_bad_rows(
    tmp_path, monkeypatch, include_stale, kind,
):
    name = "skill-a"
    eval_dir = tmp_path / "eval"
    folder = eval_dir / name
    folder.mkdir(parents=True)
    skill = tmp_path / "plugin" / "skills" / name
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\ndescription: Widget calibration\n---\n")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({
        "skills": {name: {"pattern_changed": "2.0.0"}},
        "model_baseline_prefixes": ["current-"],
    }))
    monkeypatch.setattr(distiller, "EVAL_DATA_DIR", eval_dir)
    monkeypatch.setattr(distiller, "PLUGIN_DIR", skill.parent.parent)
    monkeypatch.setattr(distiller, "MANIFEST_PATH", manifest)

    current = {
        "signal": "positive",
        "task_input": "widget calibration",
        "project": "widgets",
        "skill_version": "2.0.0",
        "model_id": "current-1",
        "injected_skills": [{"skill": name}, {"skill": "skill-b"}],
    }
    older = {
        "signal": "negative",
        "task_input": "unrelated invoices",
        "project": "widgets",
        "skill_version": "2.0.0",
        "model_id": None,
    }
    stale = {**current, "model_id": "retired-1"}
    clean = [current, stale, older]
    bad = [None, [], "not a record"]
    for value in (None, [], {}, 17):
        for field in ("signal", "task_input" if kind == "misfires" else "project"):
            bad.append({**current, field: value})
        if value is not None:
            for field in ("skill_version", "model_id"):
                bad.append({**current, field: value})
        if kind == "misfires":
            if value != []:
                bad.append({**current, "injected_skills": value})
            bad.append({**current, "injected_skills": [value]})
            bad.append({**current, "injected_skills": [{"skill": value}]})
    bad.append({**current, "signal": "unrecognized"})
    if kind == "misfires":
        bad.append({**current, "injected_skills": [{}]})
    history = folder / "sessions.jsonl"

    def encode(rows):
        return b"".join(json.dumps(row).encode("utf-8") + b"\n" for row in rows)

    analyze = distiller.analyze_misfires if kind == "misfires" else distiller.analyze_outcomes
    history.write_bytes(encode(clean))
    expected = analyze(min_examples=1, include_stale=include_stale)
    history.write_bytes(encode(clean[:1]) + b"{unfinished\n" + b'"\xff"\n' + encode(bad + clean[1:]))
    assert analyze(min_examples=1, include_stale=include_stale) == expected
    total = 3 if include_stale else 2
    count = expected["total_examples"] if kind == "misfires" else expected["outcomes"][0]["injected"]
    assert count == total


@pytest.mark.parametrize("failure", ["int-limit", "recursion-limit"])
@pytest.mark.parametrize("kind", ["misfires", "outcomes"])
def test_aggregate_reports_keep_history_after_decoder_limits(tmp_path, monkeypatch, failure, kind):
    if failure == "int-limit":
        limit = getattr(sys, "get_int_max_str_digits", lambda: 0)()
        if not limit:
            pytest.skip("integer conversion limit disabled or unavailable")
        value = b"9" * (limit + 1)
    else:
        depth = 10_000
        value = b"[" * depth + b"0" + b"]" * depth
        try:
            json.loads(value)
        except RecursionError:
            pass
        else:
            pytest.skip("JSON decoder accepts 10,000 nested arrays")

    folder = tmp_path / "eval" / "skill-a"
    folder.mkdir(parents=True)
    (tmp_path / "skills").mkdir()
    monkeypatch.setattr(distiller, "EVAL_DATA_DIR", folder.parent)
    monkeypatch.setattr(distiller, "PLUGIN_DIR", tmp_path)
    monkeypatch.setattr(distiller, "_load_skill_manifest", lambda: {})
    (folder / "sessions.jsonl").write_bytes(
        b'{"project":"widgets","signal":"positive"}\n'
        b'{"project":"widgets","signal":"positive","unused":' + value + b"}\n"
        b'{"project":"widgets","signal":"negative"}\n'
    )

    if kind == "misfires":
        report = distiller.analyze_misfires(min_examples=2)
        assert report["total_examples"] == report["misfires"][0]["injected"] == 2
    else:
        report = distiller.analyze_outcomes(min_examples=2)
        outcome, = report["outcomes"]
        assert (outcome["injected"], outcome["negative"]) == (2, 1)


@pytest.mark.parametrize("include_stale", [False, True])
@pytest.mark.parametrize("misfire_only", [
    {"task_input": None},
    {"task_input": 17},
    {"injected_skills": None},
    {"injected_skills": [{"skill": None}]},
])
def test_outcomes_count_rows_with_bad_misfire_metadata(tmp_path, monkeypatch, include_stale, misfire_only):
    folder = tmp_path / "skill-a"
    folder.mkdir()
    monkeypatch.setattr(distiller, "EVAL_DATA_DIR", tmp_path)
    monkeypatch.setattr(distiller, "_load_skill_manifest", lambda: {})
    positive = {"project": "widgets", "signal": "positive"}
    negative = {**positive, "signal": "negative", **misfire_only}
    (folder / "sessions.jsonl").write_text(
        json.dumps(positive) + "\n" + json.dumps(negative) + "\n"
    )

    report = distiller.analyze_outcomes(min_examples=2, include_stale=include_stale)

    assert report["total_pairs"] == 1
    outcome, = report["outcomes"]
    assert (outcome["injected"], outcome["negative"], outcome["negative_rate"]) == (2, 1, 0.5)


@pytest.mark.parametrize("include_stale", [False, True])
def test_misfires_count_rows_with_bad_outcomes_metadata(tmp_path, monkeypatch, include_stale):
    eval_dir = tmp_path / "eval"
    folder = eval_dir / "skill-a"
    folder.mkdir(parents=True)
    (tmp_path / "skills").mkdir()
    monkeypatch.setattr(distiller, "EVAL_DATA_DIR", eval_dir)
    monkeypatch.setattr(distiller, "PLUGIN_DIR", tmp_path)
    monkeypatch.setattr(distiller, "_load_skill_manifest", lambda: {})
    (folder / "sessions.jsonl").write_text('{"project": null, "signal": "negative"}\n')

    report = distiller.analyze_misfires(min_examples=1, include_stale=include_stale)

    assert report["total_examples"] == report["misfires"][0]["injected"] == 1
