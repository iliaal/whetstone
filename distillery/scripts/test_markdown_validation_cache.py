"""Plugin validation reuses parsed Markdown within one run."""

from collections import Counter

import pytest

import distiller
import markdown_links
from markdown_links import broken_local_links, cache_markdown_validation, link_targets, markdown_anchors


@pytest.fixture
def calls(monkeypatch):
    parser = markdown_links._parser()
    counts = {"parse": Counter(), "render": Counter()}

    def counted(kind, original):
        def run(text, *args, **kwargs):
            counts[kind][text] += 1
            return original(text, *args, **kwargs)
        return run

    monkeypatch.setattr(parser, "parse", counted("parse", parser.parse))
    monkeypatch.setattr(parser, "render", counted("render", parser.render))
    return counts


def usage(calls, text):
    rendered = calls["render"][text]
    # Rendering also calls parse; the remainder are link extractions.
    return calls["parse"][text] - rendered, rendered


@pytest.fixture
def plugin(tmp_path, monkeypatch):
    root = tmp_path / "plugins" / "whetstone"
    for kind in ("skills", "agents", "commands"):
        (root / kind).mkdir(parents=True)
    monkeypatch.setattr(distiller, "PLUGIN_DIR", root)
    return root


def messages(report):
    return sorted(
        f["message"] for f in report["findings"] if f["check"] == "BROKEN_REFERENCE_LINK"
    )


def write_skill(plugin, name, content):
    skill = plugin / "skills" / name
    (skill / "references").mkdir(parents=True)
    (skill / "SKILL.md").write_text(content, encoding="utf-8")
    return skill


def test_plugin_validation_reuses_links_and_anchors_but_rechecks_files(plugin, calls):
    body = (
        "# Start\n\n[Start](#start) [Absent](#absent)\n\n"
        "[Target](./references/target.md#real) [Other](./references/other.md)\n\n"
        "![Missing image](./references/image.png)\n"
    )
    content = "---\nname: ia-one\nclass: tool\n---\n" + body
    target = "# Real\n\n[Back](../SKILL.md#start) [Self](#real)\n"
    empty = "This reference contains no links or headings.\n"
    for name in ("ia-one", "ia-two"):
        skill = write_skill(plugin, name, content)
        (skill / "references" / "target.md").write_text(target, encoding="utf-8")
        (skill / "references" / "other.md").write_text(empty, encoding="utf-8")
    (plugin / "skills" / "ia-one" / "references" / "image.png").write_bytes(b"image")

    assert distiller.validate_plugin.__name__ == "validate_plugin"
    assert distiller.validate_plugin.__doc__.startswith("Run deterministic validation")
    first = distiller.validate_plugin()
    assert usage(calls, body) == (1, 1)
    assert usage(calls, target) == (1, 1)
    assert usage(calls, empty) == (1, 0)
    assert any("ia-two" == f["component"] and "image.png" in f["message"]
               for f in first["findings"] if f["check"] == "BROKEN_REFERENCE_LINK")

    # The next run must observe both removed targets and changed content.
    (plugin / "skills" / "ia-one" / "references" / "target.md").unlink()
    changed = target.replace("# Real", "# Changed")
    (plugin / "skills" / "ia-two" / "references" / "target.md").write_text(
        changed, encoding="utf-8"
    )
    second = distiller.validate_plugin()

    later = messages(second)
    assert any("./references/target.md#real" in m and "missing file" in m for m in later)
    assert any("./references/target.md#real" in m and "missing fragment" in m for m in later)
    assert usage(calls, body) == (2, 2)
    assert usage(calls, changed) == (1, 1)


def test_cached_content_keeps_directory_specific_results(tmp_path):
    left, right = tmp_path / "left", tmp_path / "right"
    left.mkdir()
    right.mkdir()
    (left / "target.md").write_text("# Same\n", encoding="utf-8")
    (right / "target.md").write_text("# Else\n", encoding="utf-8")
    text = "# Here\n[Link](./target.md#same) ![Image](./picture.png) [Self](#here)"

    @cache_markdown_validation
    def run():
        assert broken_local_links(text, left, repo_root=tmp_path) == [
            ("./picture.png", "missing file")
        ]
        assert broken_local_links(text, right, repo_root=tmp_path) == [
            ("./target.md#same", "missing fragment"),
            ("./picture.png", "missing file"),
        ]
        (left / "target.md").unlink()
        (left / "picture.png").write_bytes(b"image")
        assert broken_local_links(text, left, repo_root=tmp_path) == [
            ("./target.md#same", "missing file")
        ]
        return "done"

    assert run() == "done"


def test_cache_distinguishes_content_and_returns_independent_anchor_sets(calls):
    first = "# Alpha\n\n[One](./one.md)"
    second = "# Bravo\n\n[Two](./two.md)"
    @cache_markdown_validation
    def run():
        pending = link_targets(first)
        assert usage(calls, first) == (0, 0)
        assert list(pending) == ["./one.md"]
        assert list(link_targets(second)) == ["./two.md"]
        assert list(link_targets(first)) == ["./one.md"]
        a = markdown_anchors(first)
        a.clear()
        assert markdown_anchors(second) == {"bravo"}
        b = markdown_anchors(first)
        b.add("extra")
        assert markdown_anchors(first) == {"alpha"}
        for _ in range(2):
            assert list(link_targets("")) == []
            assert markdown_anchors("") == set()

    run()
    assert usage(calls, first) == (1, 1)
    assert usage(calls, second) == (1, 1)
    assert usage(calls, "") == (1, 1)


def test_cache_is_released_after_success_and_failure(plugin, calls):
    text = "# Heading\n\n[One](./one.md)"

    @cache_markdown_validation
    def inner():
        return list(link_targets(text)), markdown_anchors(text)

    @cache_markdown_validation
    def failing():
        list(link_targets(text))
        markdown_anchors(text)
        raise ValueError("stop")

    @cache_markdown_validation
    def outer():
        expected = (["./one.md"], {"heading"})
        assert (list(link_targets(text)), markdown_anchors(text)) == expected
        assert inner() == expected
        with pytest.raises(ValueError, match="stop"):
            failing()
        assert (list(link_targets(text)), markdown_anchors(text)) == expected
        return usage(calls, text)

    # Outer, inner and failing runs each parse once; outer reuse survives both.
    assert outer() == (3, 3)

    with pytest.raises(SystemExit):
        distiller.validate_plugin(component_filter="missing")
    inner()
    with pytest.raises(ValueError, match="stop"):
        failing()

    before = usage(calls, text)
    for _ in range(2):
        assert list(link_targets(text)) == ["./one.md"]
        assert markdown_anchors(text) == {"heading"}
    assert usage(calls, text) == (before[0] + 2, before[1] + 2)
