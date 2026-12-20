"""Historical rows that cannot contribute to aggregate reports are ignored."""

import json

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
        for field in ("signal", "task_input", "project"):
            bad.append({**current, field: value})
        if value is not None:
            for field in ("skill_version", "model_id"):
                bad.append({**current, field: value})
        if value != []:
            bad.append({**current, "injected_skills": value})
        bad.append({**current, "injected_skills": [value]})
        bad.append({**current, "injected_skills": [{"skill": value}]})
    bad += [{**current, "signal": "unrecognized"}, {**current, "injected_skills": [{}]}]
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
