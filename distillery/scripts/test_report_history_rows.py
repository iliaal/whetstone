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


@pytest.mark.parametrize("include_stale", [False, True])
@pytest.mark.parametrize("entrypoint", [
    "diagnose_negatives", "diagnose_emit_prompt", "diagnose_format_result",
])
def test_diagnosis_keeps_valid_history_next_to_bad_rows(
    tmp_path, monkeypatch, include_stale, entrypoint,
):
    name = "widget-skill"
    folder = tmp_path / "eval" / name
    folder.mkdir(parents=True)
    skill = tmp_path / "SKILL.md"
    skill.write_text("---\nname: widget-skill\ndescription: Widget calibration\n---\n",
                     encoding="utf-8")
    monkeypatch.setattr(distiller, "EVAL_DATA_DIR", folder.parent)
    monkeypatch.setattr(distiller, "_find_skill_path", lambda _: skill)
    monkeypatch.setattr(distiller, "_load_skill_manifest", lambda: {
        "skills": {name: {"content_changed": "2.0.0", "pattern_changed": "3.0.0"}},
        "model_baseline_prefixes": ["current-"],
    })
    response = '{"summary":"fixture diagnosis","findings":[]}'
    prompts = []

    def fake_judge(prompt, **kwargs):
        prompts.append(prompt)
        return {"status": "ok", "response": response}

    monkeypatch.setattr(distiller, "_claude_cli_request", fake_judge)
    current = {
        "signal": "negative", "session_id": "valid-first",
        "task_input": "widget calibration", "agent_output": "calibration report",
        "skill_version": "2.0.0", "model_id": "current-1",
    }
    # Pattern-only changes do not stale diagnosis examples. Legacy rows may
    # omit the prompt fields or have nullable model/version metadata.
    clean = [
        current,
        {"signal": "negative", "skill_version": "2.0.0", "model_id": None},
        {**current, "session_id": "stale-version", "skill_version": "1.0.0"},
        {**current, "session_id": "stale-model", "model_id": "retired-1"},
        {"signal": "negative", "skill_version": None},
        {**current, "signal": "positive"},
        {**current, "session_id": "valid-last", "agent_output": "final report"},
    ]
    bad = [None, [], {}, 42, "not a record", [{"signal": "negative"}]]
    for field in ("signal", "session_id", "task_input", "agent_output", "skill_version", "model_id"):
        for value in (None, 17, False, [], {}, [{"value": None}], {"value": []}):
            if value is None and field in ("skill_version", "model_id"):
                continue
            bad.append({**current, field: value})
    bad.append({**current, "signal": "unrecognized"})

    def encode(rows):
        return b"".join(json.dumps(row).encode("utf-8") + b"\n" for row in rows)

    def run():
        kwargs = {"response_text": response} if entrypoint == "diagnose_format_result" else {}
        return getattr(distiller, entrypoint)(name, include_stale=include_stale, **kwargs)

    history = folder / "sessions.jsonl"
    history.write_bytes(encode(clean))
    expected = run()
    history.write_bytes(encode(clean[:1]) + b'{unfinished\n' + b'"\xff"\n'
                        + encode(bad + clean[1:]))
    assert run() == expected
    if entrypoint == "diagnose_negatives":
        assert len(prompts) == 2 and prompts[0] == prompts[1]
    else:
        assert not prompts
    meta = expected["meta"] if entrypoint == "diagnose_emit_prompt" else expected
    assert meta["negative_count"] == (6 if include_stale else 3)
    assert meta["analyzed"] == (4 if include_stale else 3)
    assert meta["relevant_negatives"] == (4 if include_stale else 2)
    if entrypoint != "diagnose_format_result":
        prompt = expected["prompt"] if entrypoint == "diagnose_emit_prompt" else prompts[0]
        assert "valid-first" in prompt and "valid-last" in prompt
        assert ("session: ?" in prompt) == (not include_stale)


@pytest.mark.parametrize("bad_id", [17, {"id": []}, [None]])
def test_diagnose_cli_recovers_valid_session_after_malformed_harvested_id(
    tmp_path, monkeypatch, capsys, bad_id,
):
    name = "ia-widget"
    profile = tmp_path / "profile"
    project = profile / "projects" / "widgets"
    project.mkdir(parents=True)
    plugin = tmp_path / "plugin"
    skill = plugin / "skills" / name
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\nname: ia-widget\ndescription: Widget calibration\n---\n",
                                  encoding="utf-8")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(profile))
    monkeypatch.setattr(distiller, "PLUGIN_DIR", plugin)
    monkeypatch.setattr(distiller, "EVAL_DATA_DIR", tmp_path / "eval")
    monkeypatch.setattr(distiller, "MANIFEST_PATH", tmp_path / "missing-manifest.json")

    header = (
        "BEFORE STARTING: Read and follow these skill files for methodology "
        "and patterns relevant to this task:\n"
        "- /home/fixture/.claude/plugins/cache/example/whetstone/2.0.0/"
        "skills/ia-widget/SKILL.md\n"
        "If you cannot read the files, proceed with your best judgment.\n\n"
        "Calibrate the widget"
    )
    for stem, session_id in (("a", bad_id), ("b", "valid-session")):
        rows = [
            {"type": "user", "sessionId": session_id,
             "message": {"role": "user", "content": header}},
            {"type": "assistant", "sessionId": session_id,
             "message": {"role": "assistant", "content": "Calibration completed."}},
            {"type": "user", "sessionId": session_id,
             "message": {"role": "user", "content": "No, that's wrong."}},
        ]
        (project / f"{stem}.jsonl").write_text(
            "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8",
        )

    result = distiller.harvest_sessions()
    assert result["total_examples"] == 2
    history = tmp_path / "eval" / name / "sessions.jsonl"
    harvested = [json.loads(line) for line in history.read_text(encoding="utf-8").splitlines()]
    assert [row["session_id"] for row in harvested] == [bad_id, "valid-session"]
    assert all(row["signal"] == "negative" for row in harvested)

    monkeypatch.setattr(sys, "argv",
                        ["distiller.py", "diagnose-negatives", name, "--emit-prompt"])
    distiller.main()
    report = json.loads(capsys.readouterr().out)
    assert report["count"] == report["meta"]["negative_count"] == 1
    assert "valid-sessio" in report["prompt"]
