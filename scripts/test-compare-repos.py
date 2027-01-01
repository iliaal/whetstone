#!/usr/bin/env python3
"""Regression tests for comparison CLI discovery and filtering (stdlib only)."""

import json
import os
import runpy
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch


SCRIPT = Path(__file__).with_name("compare-repos.py")


class KeywordTests(unittest.TestCase):
    def test_casefolded_and_multiline_keywords(self):
        extract = runpy.run_path(str(SCRIPT))["extract_keywords"]
        text = (
            "## Warm-up résumé\n"
            "someTRİGGERſ:\t'First', Second\n"
            "KEYWORD:\n  Third\n"
            "Pattern: Fourth\n"
            "tEyWoRd: not a match\n"
            "pRigGer: not a match\n"
        )
        self.assertEqual(
            extract(text, "ia-report"),
            ["first", "fourth", "report", "rsum", "second", "third", "warmup"],
        )


class UnmatchedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        module = runpy.run_path(str(SCRIPT))
        cls.component = module["Component"]
        cls.find_overlaps = staticmethod(module["find_overlaps"])
        cls.find_unmatched_from_overlaps = staticmethod(module["find_unmatched"])

    def find_unmatched(self, external, ours, threshold=0.15):
        overlaps = self.find_overlaps(ours, external, threshold)
        return self.find_unmatched_from_overlaps(external, ours, overlaps, threshold)

    def make(self, name, *, kind="skill", keywords=()):
        return self.component(kind=kind, name=name, repo="fixture", path=name,
                              keywords=list(keywords))

    def test_similarity_match_can_appear_anywhere_in_local_catalog(self):
        external = self.make("release-guide", keywords=["deploy", "deploy"])
        match = self.make("ia-publish-guide", keywords=["deploy"])
        unrelated = self.make("database", keywords=["sql"])
        wrong_kind = self.make("release-guide", kind="agent", keywords=["deploy"])
        # Name Jaccard 1/3 and keyword Jaccard 1 give a score of 0.6.
        for ours in ([match, unrelated, wrong_kind], [unrelated, wrong_kind, match]):
            for threshold, expected in ((0.15, []), (0.6, []),
                                        (0.6000000000000001, [external])):
                with self.subTest(ours=ours, threshold=threshold):
                    self.assertEqual(self.find_unmatched([external], ours, threshold), expected)

    def test_exact_name_exemption_is_kind_scoped_even_above_maximum_score(self):
        ours = [self.make("ia-review", keywords=["local"])]
        exact = self.make("review", keywords=["external"])
        wrong_kind = self.make("review", kind="agent")
        different_case = self.make("Review")
        self.assertEqual(self.find_unmatched([exact, wrong_kind, different_case], ours, 2),
                         [wrong_kind, different_case])

    def test_empty_and_wrong_kind_catalogs_keep_zero_score_boundary(self):
        external = self.make("review")
        for ours in ([], [self.make("review", kind="agent")]):
            for threshold in (-1, 0, 0.15, 2):
                with self.subTest(ours=ours, threshold=threshold):
                    self.assertEqual(self.find_unmatched([external], ours, threshold),
                                     [external] if threshold > 0 else [])

    def test_unmatched_order_duplicates_and_later_mutations_are_preserved(self):
        first = self.make("first", keywords=["missing"])
        last = self.make("last", keywords=["present"])
        same_name_gap = self.make("last", keywords=["missing"])
        ours = self.make("local", keywords=["present"])
        external = [first, last, same_name_gap, first]
        self.assertEqual(self.find_unmatched(external, [ours]), [first, same_name_gap, first])
        ours.keywords[:] = ["missing"]
        self.assertEqual(self.find_unmatched(external, [ours]), [last])
        ours.name = "ia-last"
        self.assertEqual(self.find_unmatched(external, [ours]), [])


    def test_overlap_order_and_scores_for_normalized_names(self):
        ours = [self.make("ia-review_guide", keywords=["test", "test", "deploy"]),
                self.make("ia-", kind="agent")]
        a = self.make("review-guide", keywords=["test"])
        b = self.make("REVIEW_GUIDE", keywords=["test"])
        exact_empty = self.make("", kind="agent")
        unrelated = self.make("empty")
        external = [a, b, a, exact_empty, unrelated]
        overlaps = self.find_overlaps(ours, external, 0)
        self.assertEqual(
            [(match.ours, match.theirs, match.similarity) for match in overlaps],
            [(ours[0], a, 0.8), (ours[0], b, 0.8), (ours[0], a, 0.8),
             (ours[1], exact_empty, 0.6), (ours[0], unrelated, 0.0)],
        )

    def test_large_catalog_scores_only_possible_positive_matches_in_order(self):
        module = runpy.run_path(str(SCRIPT))
        namespace = module["find_overlaps"].__globals__
        score = Mock(wraps=namespace["combined_similarity"])
        local = [self.make("ia-review_guide", keywords=["deploy"]),
                 self.make("ia-", kind="agent")]
        first = self.make("review-guide", keywords=["deploy"])
        second = self.make("REVIEW_GUIDE", keywords=["deploy"])
        keyword = self.make("ship", keywords=["deploy"])
        empty = self.make("", kind="agent")
        # 'deploy' is a name word here, not a keyword.
        cross_channel = self.make("deploy")
        wrong_kind = self.make("review-guide", kind="agent", keywords=["deploy"])
        unrelated = [self.make(f"unrelated-{i}") for i in range(130)]
        catalog = unrelated + [second, cross_channel, wrong_kind, first, second, empty, keyword]
        with patch.dict(namespace, {"combined_similarity": score}):
            matches = module["find_overlaps"](local, catalog)
        self.assertEqual([(m.theirs, m.similarity) for m in matches],
                         [(second, 1.0), (first, 1.0), (second, 1.0),
                          (empty, 0.6), (keyword, 0.4)])
        self.assertEqual(score.call_count, 5)
        # A nonpositive threshold must still score disjoint pairs.
        zero = module["find_overlaps"](local, catalog, 0)
        self.assertEqual([m.theirs for m in zero if m.similarity == 0],
                         unrelated + [cross_channel, wrong_kind])

    def test_overlap_prepares_each_catalog_entry_once(self):
        module = runpy.run_path(str(SCRIPT))
        namespace = module["find_overlaps"].__globals__
        prepare = Mock(wraps=namespace["similarity_features"])
        local = [self.make("ia-review"), self.make("ia-testing")]
        external = [self.make("review"), self.make("testing"), self.make("triage")]
        with patch.dict(namespace, {"similarity_features": prepare}):
            matches = module["find_overlaps"](local, external)
        self.assertEqual([match.theirs.name for match in matches], ["review", "testing"])
        self.assertEqual([call.args[0] for call in prepare.call_args_list], external + local)


class BlockScalarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parse = staticmethod(runpy.run_path(str(SCRIPT))["parse_frontmatter"])

    def test_nested_mapping_fields_do_not_replace_catalog_metadata(self):
        for prefix in ("", "  "):
            with self.subTest(prefix=prefix):
                raw = "---\n" + "\n".join(prefix + line for line in [
                    "name: review", "description: Review code.", "metadata:",
                    "  name: nested", "  description: Nested metadata.",
                    "  options:", "    class: nested", "class: discipline",
                ]) + "\n---\n"
                self.assertEqual(self.parse(raw), {
                    "name": "review", "description": "Review code.",
                    "metadata": "", "class": "discipline",
                })

    def test_closing_delimiter_at_eof_preserves_metadata(self):
        for newline in ("\n", "\r\n"):
            for trailing in ("", " ", "\t"):
                with self.subTest(newline=newline, trailing=trailing):
                    raw = newline.join(["---", "name: review", "description: Review code.",
                                        "---" + trailing])
                    self.assertEqual(self.parse(raw), {
                        "name": "review", "description": "Review code.",
                    })

    def test_only_complete_unindented_delimiter_lines_close_frontmatter(self):
        for delimiter in ("  ---", "---not-a-delimiter", "----"):
            with self.subTest(delimiter=delimiter):
                raw = "---\nname: review\n" + delimiter + "\n"
                self.assertEqual(self.parse(raw), {})

    def test_all_block_headers_keep_body_keys_inside_description(self):
        for style in ("|", ">"):
            for indicator in ("", *map(str, range(1, 10))):
                for chomp in ("", "+", "-"):
                    for suffix in {indicator + chomp, chomp + indicator}:
                        for comment in ("", " # display text"):
                            for newline in ("\n", "\r\n"):
                                for blank in ([], [""]):
                                    marker = style + suffix + comment
                                    with self.subTest(marker=marker, newline=newline, blank=blank):
                                        indent = " " * int(indicator or 2)
                                        raw = newline.join([
                                            "---", "name: original", f"description: {marker}",
                                            indent + "Review code.", *blank,
                                            indent + "description: preserve this text.",
                                            indent + "name: still prose.",
                                            "class: discipline", "---", "",
                                        ])
                                        self.assertEqual(self.parse(raw), {
                                            "name": "original",
                                            "description": "Review code. description: preserve this text. name: still prose.",
                                            "class": "discipline",
                                        })

    def test_quoted_and_non_header_values_keep_existing_interpretation(self):
        for value in ('"|"', "'|2-'", '">+2"', "| prose", "> prose", "|0", ">10", "|++", "|-+", "|2-#text"):
            with self.subTest(value=value):
                self.assertEqual(self.parse(
                    f"---\nname: original\ndescription: {value}\nclass: discipline\n---\n"
                ), {"name": "original", "description": value.strip('\"').strip("'"), "class": "discipline"})

    def test_empty_and_indented_block_fields_stop_at_sibling(self):
        for marker in ("|", "|2-", "|-2", ">2+", ">+2"):
            for prefix in ("", "  "):
                for body, expected in (("", ""), ("\n", ""),
                                       (prefix + "  First.\n\n" + prefix + "  Second.\n", "First. Second.")):
                    with self.subTest(marker=marker, prefix=prefix, body=body):
                        self.assertEqual(self.parse(
                            "---\n" + prefix + f"description: {marker}\n" + body
                            + prefix + "name: sibling\n---\n"
                        ), {"description": expected, "name": "sibling"})


class ReportWriteTests(unittest.TestCase):
    def test_failed_replacement_leaves_previous_report_and_cleans_temp(self):
        write_report = runpy.run_path(str(SCRIPT))["write_report"]
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "report.md"
            path.write_bytes(b"old report")
            with patch.object(Path, "replace", side_effect=OSError("fixture replacement failure")):
                with self.assertRaisesRegex(OSError, "fixture replacement failure"):
                    write_report(path, "new report")
            self.assertEqual(path.read_bytes(), b"old report")
            self.assertEqual(list(path.parent.iterdir()), [path])


class CatalogWriteTests(unittest.TestCase):
    def setUp(self):
        module = runpy.run_path(str(SCRIPT))
        self.save_catalog = module["save_catalog"]
        self.load_catalog = module["load_catalog"]
        self.component = module["Component"](
            kind="skill", name="review", repo="external", path="skills/review/SKILL.md",
            description="Review café changes.", keywords=["review"], line_count=17,
            has_references=True, reference_files=["references/check.md"],
        )

    def test_cache_refresh_preserves_old_catalog_after_partial_write(self):
        # Reuse the real old catalog, not a sentinel that could never be loaded.
        for scanned_repos in (None, ["external", "empty"]):
            for filename in ("ours.json", "external.json"):
                with self.subTest(scanned_repos=scanned_repos, filename=filename):
                    with tempfile.TemporaryDirectory() as root:
                        path = Path(root) / filename
                        self.save_catalog([self.component], path, scanned_repos=scanned_repos)
                        before = path.read_bytes()
                        original_write = Path.write_bytes

                        def partial_write(target, data, *args, **kwargs):
                            prefix = data[:12]
                            if isinstance(prefix, str):
                                prefix = prefix.encode("utf-8")
                            original_write(target, prefix)
                            raise OSError("fixture incomplete cache write")

                        with (patch.object(Path, "write_text", partial_write),
                              patch.object(Path, "write_bytes", partial_write)):
                            with self.assertRaisesRegex(OSError, "incomplete cache write"):
                                self.save_catalog([], path, scanned_repos=scanned_repos)
                        self.assertEqual(path.read_bytes(), before)
                        rows, names = self.load_catalog(path)
                        self.assertEqual([row.name for row in rows], ["review"])
                        self.assertEqual(names, scanned_repos)
                        self.assertEqual(list(path.parent.iterdir()), [path])

    def test_short_write_never_replaces_report_or_catalog(self):
        write_report = runpy.run_path(str(SCRIPT))["write_report"]
        for label, writer in (
            ("report", lambda path: write_report(path, "new report")),
            ("catalog", lambda path: self.save_catalog([self.component], path)),
        ):
            with self.subTest(label=label):
                with tempfile.TemporaryDirectory() as root:
                    path = Path(root) / "output"
                    path.write_bytes(b"previous output")
                    original_write = Path.write_bytes

                    def short_write(target, data):
                        return original_write(target, data[:1])

                    with patch.object(Path, "write_bytes", short_write):
                        with self.assertRaisesRegex(OSError, f"Incomplete {label} write"):
                            writer(path)
                    self.assertEqual(path.read_bytes(), b"previous output")
                    self.assertEqual(list(path.parent.iterdir()), [path])

    def test_failed_catalog_replacement_leaves_previous_file(self):
        for scanned_repos in (None, ["external"]):
            with self.subTest(scanned_repos=scanned_repos):
                with tempfile.TemporaryDirectory() as root:
                    path = Path(root) / "external.json"
                    self.save_catalog([self.component], path, scanned_repos=scanned_repos)
                    before = path.read_bytes()
                    with patch.object(Path, "replace", side_effect=OSError("fixture replacement failure")):
                        with self.assertRaisesRegex(OSError, "replacement failure"):
                            self.save_catalog([], path, scanned_repos=scanned_repos)
                    self.assertEqual(path.read_bytes(), before)
                    self.assertEqual(list(path.parent.iterdir()), [path])

    def test_successful_catalog_refresh_preserves_format_and_file_mode(self):
        for scanned_repos in (None, ["external", "empty"]):
            with self.subTest(scanned_repos=scanned_repos):
                with tempfile.TemporaryDirectory() as root:
                    path = Path(root) / "nested" / "external.json"
                    self.save_catalog([self.component], path, scanned_repos=scanned_repos)
                    before = path.read_bytes()
                    if os.name != "nt":
                        path.chmod(0o640)
                    self.save_catalog([self.component], path, scanned_repos=scanned_repos)
                    self.assertEqual(path.read_bytes(), before)
                    self.save_catalog([], path, scanned_repos=scanned_repos)
                    payload = [] if scanned_repos is None else {
                        "version": 1, "scanned_repos": scanned_repos, "components": [],
                    }
                    self.assertEqual(path.read_bytes(), json.dumps(payload, indent=2)
                                     .replace("\n", os.linesep).encode("utf-8"))
                    self.assertEqual(self.load_catalog(path), ([], scanned_repos))
                    if os.name != "nt":
                        self.assertEqual(path.stat().st_mode & 0o777, 0o640)
                    self.assertEqual(list(path.parent.iterdir()), [path])


class RepositoryDiscoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.checkout = self.root / "whetstone"
        self.script = self.checkout / "scripts" / SCRIPT.name
        self.script.parent.mkdir(parents=True)
        shutil.copyfile(SCRIPT, self.script)
        self.write(self.checkout, "plugins/whetstone/agents/ia-local.md", "# Local\n")

    def write(self, root, relative, text="---\ndescription: Review changes.\n---\n# Review\n"):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_type_filter_keeps_recognized_repo_with_no_selected_components(self):
        for path, selected in (("agents/review.md", "skills"),
                               ("skills/review/SKILL.md", "agents")):
            with self.subTest(path=path, selected=selected):
                repo = self.root / selected
                self.write(repo, path)
                output = self.root / "filtered.md"
                for mode in ((repo,), ("--report-only",)):
                    self.run_cli("--type", selected, "--output", output, *mode)
                    report = output.read_text()
                    self.assertIn(f"- **{selected}**: 0 skills, 0 agents", report)
                    self.assertNotIn("layout not recognized", report)
                    self.assertIn("- External components scanned: 1", report)

    def test_report_only_scores_each_pair_once(self):
        self.write(self.checkout, ".compare-cache/external.json", json.dumps([{
            "kind": "agent", "name": "unrelated", "repo": "fixture",
            "path": "agents/unrelated.md",
        }]))
        output = self.root / "report.md"
        module = runpy.run_path(str(self.script))
        namespace = module["main"].__globals__
        score = Mock(wraps=namespace["combined_similarity"])
        with (
            patch.object(sys, "argv", [str(self.script), "--report-only", "--output", str(output)]),
            patch("sys.stderr"),
            patch("sys.stdout"),
            patch.dict(namespace, {"combined_similarity": score}),
        ):
            module["main"]()
        self.assertEqual(score.call_count, 1)
        self.assertIn("unrelated", output.read_text(encoding="utf-8"))

    def test_report_only_reuses_successfully_scanned_empty_catalog(self):
        repo = self.root / "unsupported-collection"
        (repo / "unsupported" / ".git").mkdir(parents=True)
        self.write(repo, "unsupported/README.md", "# No supported components\n")
        self.run_cli("--catalog", repo)
        cache = self.checkout / ".compare-cache/external.json"
        self.assertEqual(json.loads(cache.read_text())["components"], [])
        for kind in ((), ("--type", "skills"), ("--type", "agents")):
            with self.subTest(kind=kind):
                self.assertEqual(self.run_cli("--report-only", "--catalog", *kind).stdout, "")
                output = self.root / "empty-report.md"
                result = self.run_cli("--report-only", "--output", output, *kind)
                self.assertIn("External: 0 skills, 0 agents", result.stdout)
                self.assertIn("- External components scanned: 0", output.read_text())
                self.assertIn("- **unsupported**: 0 components (layout not recognized)", output.read_text())
                self.assertIn("- Overlapping matches: 0", output.read_text())
                self.assertIn("- Unmatched external: 0", output.read_text())
        self.assertEqual(json.loads(cache.read_text())["components"], [])

    def test_report_only_preserves_mixed_repository_inventory(self):
        collection = self.root / "mix"
        self.write(collection, "recognized/skills/build/SKILL.md")
        self.write(collection, "unrecognized/README.md", "# No plugin components\n")
        for name in ("recognized", "unrecognized"):
            (collection / name / ".git").mkdir()
        sections = []
        output = self.root / "inventory.md"
        for inputs in ((collection,), ("--report-only",)):
            self.run_cli("--output", output, *inputs)
            lines = output.read_text().split("## External Repos Scanned\n", 1)[1]
            inventory = lines.split("\n## ", 1)[0]
            self.assertIn("- **recognized**: 1 skills, 0 agents", inventory)
            self.assertIn("- **unrecognized**: 0 components (layout not recognized)", inventory)
            sections.append(inventory)
        self.assertEqual(sections[0], sections[1])

    def test_report_only_rejects_invalid_catalog_payloads_without_writing(self):
        valid = {"kind": "skill", "name": "review", "repo": "fixture",
                 "path": "skills/review/SKILL.md"}
        invalid_rows = (None, [], {"kind": "skill"}, {**valid, "kind": []},
                        {**valid, "kind": "command"}, {**valid, "name": None},
                        {**valid, "repo": 2}, {**valid, "path": {}},
                        {**valid, "description": None}, {**valid, "keywords": "review"},
                        {**valid, "keywords": [["review"]]}, {**valid, "keywords": [None]},
                        {**valid, "line_count": True}, {**valid, "line_count": -1},
                        {**valid, "has_references": "false"},
                        {**valid, "reference_files": [None]})
        payloads = ["{}", '{"version":true,"components":[],"scanned_repos":[]}',
                    '{"version":1,"components":[],"scanned_repos":[null]}',
                    '{"version":1,"components":[],"scanned_repos":[["a"]]}',
                    '{"version":1,"components":{},"scanned_repos":[]}',
                    '""', "null", "0", "false", "{"]
        for row in invalid_rows:
            payloads.extend((json.dumps([valid, row]),
                             json.dumps({"version": 1, "scanned_repos": ["fixture"],
                                         "components": [valid, row]})))
        cache = self.checkout / ".compare-cache"
        output = self.root / "report.md"
        self.write(self.checkout, ".compare-cache/ours.json", "our previous catalog")
        output.write_text("previous report", encoding="utf-8")
        for payload in payloads:
            for mode in ((), ("--catalog",)):
                with self.subTest(payload=payload, mode=mode):
                    self.write(self.checkout, ".compare-cache/external.json", payload)
                    before = {path: path.read_bytes()
                              for path in [output, *sorted(cache.iterdir())]}
                    result = subprocess.run(
                        [sys.executable, str(self.script), "--report-only",
                         "--output", str(output), *mode],
                        cwd=self.root, capture_output=True, text=True, timeout=10,
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("Cannot reuse external catalog", result.stderr)
                    self.assertIn("Run without --report-only", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertNotIn("Scanning", result.stderr)
                    self.assertEqual(result.stdout, "")
                    self.assertEqual({path: path.read_bytes() for path in before}, before)

    def test_report_only_still_rejects_missing_catalog(self):
        for mode in ((), ("--catalog",)):
            with self.subTest(mode=mode):
                result = subprocess.run(
                    [sys.executable, str(self.script), "--report-only", *mode],
                    cwd=self.root, capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(result.returncode, 1)
                self.assertIn("No cached external catalog.", result.stderr)
                self.assertFalse((self.checkout / ".compare-cache").exists())

    @unittest.skipUnless(sys.platform.startswith("linux") and sys.getfilesystemencoding() == "utf-8",
                         "requires Linux UTF-8 filename decoding")
    def test_report_only_renders_non_utf8_filename_from_scan(self):
        repo = self.root / "external"
        name = os.fsdecode(b"legacy-\xff")
        self.write(repo, f"agents/{name}.md")
        self.write(repo, "agents/résumé.md")
        env = {**os.environ, "PYTHONIOENCODING": "utf-8:strict"}

        def run_strict(*args):
            result = subprocess.run(
                [sys.executable, str(self.script), *map(str, args)],
                cwd=self.root, env=env, capture_output=True, encoding="utf-8", timeout=10,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout

        scan = run_strict(repo, "--catalog")
        self.assertIn(r"[A] external/legacy-\udcff", scan)
        self.assertIn("[A] external/résumé", scan)
        cache = self.checkout / ".compare-cache/external.json"
        original_cache = cache.read_bytes()
        self.assertIn(name, [row["name"] for row in json.loads(original_cache)["components"]])
        self.assertEqual(run_strict("--report-only", "--catalog"), scan)
        self.assertEqual(cache.read_bytes(), original_cache)

        output = self.root / "report.md"
        output.write_bytes(b"old report")
        output.chmod(0o640)
        run_strict("--report-only", "--output", output)
        cached_report = output.read_text(encoding="utf-8")
        self.assertIn(r"| agent | legacy-\udcff |", cached_report)
        self.assertIn("| agent | résumé |", cached_report)
        self.assertEqual(cache.read_bytes(), original_cache)
        self.assertEqual(output.stat().st_mode & 0o777, 0o640)

        run_strict(repo, "--output", output)
        fresh_report = output.read_text(encoding="utf-8")
        self.assertEqual(fresh_report.splitlines()[3:], cached_report.splitlines()[3:])

    @unittest.skipUnless(sys.getfilesystemencoding() == "utf-8" and os.name == "posix",
                         "requires UTF-8 filename decoding with surrogateescape")
    def test_strict_catalog_and_report_render_legacy_cached_skill_description(self):
        description = "Résumé " + os.fsdecode(b"legacy-\xff")
        payload = [{"kind": "skill", "name": "review", "repo": "archive",
                    "path": "skills/review/SKILL.md", "description": description}]
        data = json.dumps(payload)
        self.write(self.checkout, ".compare-cache/external.json", data)
        output = self.root / "report.md"
        for args in (("--catalog",), ("--output", str(output))):
            with self.subTest(args=args):
                result = subprocess.run(
                    [sys.executable, str(self.script), "--report-only", *args],
                    cwd=self.root, env={**os.environ, "PYTHONIOENCODING": "utf-8:strict"},
                    capture_output=True, encoding="utf-8", timeout=10,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                rendered = result.stdout if args == ("--catalog",) else output.read_text("utf-8")
                self.assertIn(r"Résumé legacy-\udcff", rendered)
        self.assertEqual((self.checkout / ".compare-cache/external.json").read_text(), data)

    def run_cli(self, *args):
        result = subprocess.run(
            [sys.executable, str(self.script), *map(str, args)], cwd=self.root,
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def make_agents_repo(self, name="agent-only", *, versioned=True):
        repo = self.root / name
        self.write(repo, "agents/reviewer.md")
        self.write(repo, "agents/quality/tester.md")
        if versioned:
            (repo / ".git").mkdir()
        return repo

    def test_catalog_and_report_paths_resolve_from_repository_roots(self):
        renamed_checkout = self.root / "custom-checkout"
        self.checkout.rename(renamed_checkout)
        self.checkout = renamed_checkout
        self.script = self.checkout / "scripts" / SCRIPT.name
        layouts = (
            ("skill", "skills/{name}/SKILL.md", "root-skill"),
            ("agent", "agents/nested/{name}.md", "root-agent"),
            ("skill", "plugins/first/skills/{name}/SKILL.md", "plugin-skill"),
            ("agent", "plugins/first/agents/nested/{name}.md", "plugin-agent"),
            ("skill", "plugins/second plugin/skills/{name}/SKILL.md", "plugin-skill"),
            ("agent", "plugins/second plugin/agents/{name}.md", "plugin-agent"),
            ("agent", "categories/review team/nested/{name}.md", "category-agent"),
        )
        repo = self.root / "external repo"
        expected = {"ours": {}, "external": {}}
        # Keep the same names in multiple plugins: paths, not names, identify files.
        for kind, template, name in layouts:
            for label, root, prefix in (("ours", self.checkout, "ia-"),
                                        ("external", repo, "")):
                relative = template.format(name=prefix + name)
                self.write(root, relative, "---\ndescription: Review changes.\n---\n# Review\n")
                expected[label][relative] = (kind, prefix + name)
        expected["ours"]["plugins/whetstone/agents/ia-local.md"] = ("agent", "ia-local")
        output = self.root / "paths.md"
        for mode in ((repo,), ("--report-only",)):
            for filter_kind in (None, "skills", "agents"):
                with self.subTest(mode=mode, filter_kind=filter_kind):
                    flags = ("--type", filter_kind) if filter_kind else ()
                    self.run_cli("--output", output, *flags, *mode)
                    report = output.read_text(encoding="utf-8")
                    for label, root, caption in (("ours", self.checkout, "Our"),
                                                  ("external", repo, "Their")):
                        cache = self.checkout / ".compare-cache" / f"{label}.json"
                        components = json.loads(cache.read_text())
                        if label == "external":
                            components = components["components"]
                        self.assertEqual({c["path"]: (c["kind"], c["name"])
                                          for c in components}, expected[label])
                        self.assertEqual(len(components), len(expected[label]))
                        for relative, (kind, name) in expected[label].items():
                            self.assertTrue((root / relative).is_file(), relative)
                            if name == "ia-local":
                                continue  # No high-similarity external counterpart.
                            path_line = f"  - {caption} path: `{relative}`\n"
                            if filter_kind is None or kind + "s" == filter_kind:
                                self.assertIn(path_line, report)
                            else:
                                self.assertNotIn(path_line, report)

    def test_block_descriptions_survive_scanning_cache_and_report(self):
        description = "Review changes: inspect code. description: keep this text."
        repo = self.root / "folded"
        for marker in (">", ">-", ">+", ">- # folded description",
                       "|", "|-", "|+", "|2", "|2-", "|-2", ">2+", ">+2 # folded"):
            for newline in ("\n", "\r\n"):
                with self.subTest(marker=marker, newline=repr(newline)):
                    content = newline.join([
                        "---", "name: review", f"description: {marker}",
                        "  Review changes: inspect code.",
                        "  description: keep this text.", "class: discipline",
                        "---", "# Review", "",
                    ])
                    self.write(repo, "skills/review/SKILL.md", content)
                    self.write(repo, "agents/review.md", content)
                    for args in ((repo,), ("--report-only",)):
                        result = self.run_cli("--catalog", *args)
                        self.assertEqual(result.stdout.count("    " + description + "\n"), 2)
                        cache = self.checkout / ".compare-cache/external.json"
                        self.assertEqual([c["description"] for c in json.loads(cache.read_text())["components"]],
                                         [description, description])
                        output = self.root / "folded.md"
                        self.run_cli("--output", output, *args)
                        self.assertEqual(output.read_text().count(description), 2)

    def test_folded_descriptions_stop_at_same_indentation(self):
        repo = self.root / "indented"
        for body, expected in (("    First paragraph.\n\n    Second paragraph.\n",
                                "First paragraph. Second paragraph."), ("", "")):
            with self.subTest(body=body):
                self.write(repo, "skills/review/SKILL.md",
                           "---\n  description: >-\n" + body
                           + "  name: review\n---\n# Review\n")
                self.run_cli("--catalog", repo)
                cache = self.checkout / ".compare-cache/external.json"
                self.assertEqual(json.loads(cache.read_text())["components"][0]["description"], expected)

    def test_catalog_reads_utf8_markdown_independent_of_locale(self):
        repo = self.root / "external"
        inputs = {
            "skills/review/SKILL.md": "Résumé de révision — 東京",
            "agents/quality/reviewer.md": "Révision du code — 北京",
        }
        for relative, description in inputs.items():
            path = repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(f"---\ndescription: {description}\n---\n".encode() + b"Legacy \xff")
        env = {
            **os.environ, "LC_ALL": "C", "PYTHONUTF8": "0",
            "PYTHONCOERCECLOCALE": "0", "PYTHONIOENCODING": "utf-8:strict",
        }
        for source in ([str(repo)], ["--report-only"]):
            result = subprocess.run(
                [sys.executable, str(self.script), "--catalog", *source],
                cwd=self.root, env=env, capture_output=True, encoding="utf-8", timeout=10,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            for description in inputs.values():
                with self.subTest(source=source, description=description):
                    self.assertIn("    " + description + "\n", result.stdout)
            output = self.root / "report.md"
            report = subprocess.run(
                [sys.executable, str(self.script), "--output", str(output), *source],
                cwd=self.root, env=env, capture_output=True, encoding="utf-8", timeout=10,
            )
            self.assertEqual(report.returncode, 0, report.stderr)
            text = output.read_text(encoding="utf-8")
            for description in inputs.values():
                self.assertIn(description, text)

    def test_inline_descriptions_keep_existing_catalog_text(self):
        repo = self.root / "inline"
        for value, expected in (("Review changes.", "Review changes."),
                                ('"Review: changes."', "Review: changes."),
                                ("'>'", ">"), ('">-"', ">-")):
            with self.subTest(value=value):
                self.write(repo, "skills/review/SKILL.md",
                           f"---\ndescription: {value}\nname: review\n---\n# Review\n")
                result = self.run_cli("--catalog", repo)
                self.assertIn("    " + expected + "\n", result.stdout)

    def test_catalog_type_filters_display_without_narrowing_cache(self):
        repo = self.root / "mixed"
        self.write(repo, "skills/build/SKILL.md", "# Build\n")
        self.write(repo, "agents/reviewer.md", "# Review\n")
        agent = "[A] mixed/reviewer (1 lines)\n"
        skill = "[S] mixed/build (1 lines)\n"
        for kind, expected in (("skills", skill), ("agents", agent), (None, agent + skill)):
            for mode in ((repo,), ("--report-only",)):
                with self.subTest(kind=kind, mode=mode):
                    options = ("--type", kind) if kind else ()
                    result = self.run_cli("--catalog", *options, *mode)
                    self.assertEqual(result.stdout, expected)
                    cache = self.checkout / ".compare-cache/external.json"
                    self.assertEqual({c["kind"] for c in json.loads(cache.read_text())["components"]},
                                     {"skill", "agent"})

    def test_missing_repo_paths_do_not_create_or_replace_cache(self):
        cache = self.checkout / ".compare-cache"
        output = self.root / "comparison.md"
        for populated in (False, True):
            for mode in ((), ("--catalog",)):
                with self.subTest(populated=populated, mode=mode):
                    shutil.rmtree(cache, ignore_errors=True)
                    if populated:
                        self.write(self.checkout, ".compare-cache/ours.json", "ours sentinel\n")
                        self.write(self.checkout, ".compare-cache/external.json", "external sentinel\n")
                    output.write_text("report sentinel\n", encoding="utf-8")
                    before = {path.name: path.read_bytes() for path in cache.glob("*")}
                    result = subprocess.run(
                        [sys.executable, str(self.script), "--output", str(output), *mode],
                        cwd=self.root, capture_output=True, text=True, timeout=10,
                    )
                    self.assertEqual({path.name: path.read_bytes() for path in cache.glob("*")}, before)
                    self.assertEqual(cache.exists(), populated)
                    self.assertEqual(output.read_text(encoding="utf-8"), "report sentinel\n")
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, "")
                    self.assertEqual(result.stderr, "Provide repo path(s) or use --report-only\n")

    def test_invalid_repo_paths_fail_before_scanning_or_writing(self):
        repo = self.make_agents_repo()
        missing = self.root / "missing"
        regular_file = self.root / "not-a-directory"
        regular_file.write_text("not a repository\n", encoding="utf-8")
        output = self.root / "comparison.md"
        self.run_cli("--output", output, repo)
        tracked = [output, *sorted((self.checkout / ".compare-cache").iterdir())]
        before = {path: path.read_bytes() for path in tracked}
        for invalid in (missing, regular_file):
            for paths in ((invalid,), (repo, invalid), (invalid, repo)):
                for mode in ((), ("--catalog",)):
                    with self.subTest(invalid=invalid.name, paths=paths, mode=mode):
                        result = subprocess.run(
                            [sys.executable, str(self.script), "--output", str(output),
                             *mode, *map(str, paths)], cwd=self.root,
                            capture_output=True, text=True, timeout=10,
                        )
                        self.assertEqual(result.returncode, 2, result.stderr)
                        self.assertIn("Repository path is not a directory:", result.stderr)
                        self.assertIn(str(invalid), result.stderr)
                        self.assertNotIn("Scanning", result.stderr)
                        self.assertEqual(result.stdout, "")
                        self.assertEqual({path: path.read_bytes() for path in tracked}, before)

    def test_valid_empty_directory_still_replaces_external_catalog(self):
        repo = self.make_agents_repo()
        self.run_cli("--catalog", repo)
        empty = self.root / "empty"
        empty.mkdir()
        self.assertEqual(self.run_cli("--catalog", empty).stdout, "")
        cache = self.checkout / ".compare-cache/external.json"
        self.assertEqual(json.loads(cache.read_text())["components"], [])
        self.assertEqual(self.run_cli("--report-only", "--catalog").stdout, "")

    def test_nonfinite_thresholds_fail_before_scanning_or_writing(self):
        repo = self.make_agents_repo()
        output = self.root / "comparison.md"
        self.write(self.checkout, ".compare-cache/ours.json", "ours sentinel\n")
        self.write(self.checkout, ".compare-cache/external.json", "external sentinel\n")
        output.write_text("report sentinel\n", encoding="utf-8")
        tracked = [output, *sorted((self.checkout / ".compare-cache").iterdir())]
        before = {path: path.read_bytes() for path in tracked}
        for value in ("nan", "NaN", "+nan", "-nan", "inf", "+inf", "-inf",
                      "Infinity", "-Infinity", "1e999", "-1e999"):
            for mode in ((str(repo),), ("--report-only",), ("--catalog", str(repo))):
                with self.subTest(value=value, mode=mode):
                    result = subprocess.run(
                        [sys.executable, str(self.script), f"--threshold={value}",
                         "--output", str(output), *mode], cwd=self.root,
                        capture_output=True, text=True, timeout=10,
                    )
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("--threshold must be finite", result.stderr)
                    self.assertEqual(result.stdout, "")
                    self.assertNotIn("Scanning", result.stderr)
                    self.assertEqual({path: path.read_bytes() for path in tracked}, before)

    def test_finite_thresholds_keep_existing_matching_semantics(self):
        self.write(self.checkout, "plugins/whetstone/agents/ia-review.md", "# Review\n")
        repo = self.root / "matching"
        self.write(repo, "agents/review.md", "# Review\n")
        (repo / ".git").mkdir()
        output = self.root / "comparison.md"
        for value, count in (("-1", 2), ("0", 2), ("0.15", 1), ("0.9999999999999999", 1),
                             ("1", 1), ("1.0000000000000002", 0), ("2", 0)):
            for mode in ((repo,), ("--report-only",)):
                with self.subTest(value=value, mode=mode):
                    result = self.run_cli(f"--threshold={value}", "--output", output, *mode)
                    self.assertIn(f"Overlaps: {count} total", result.stdout)

    def test_same_name_of_different_kind_is_reported_as_gap(self):
        for local_kind, external_kind in (("skills", "agents"), ("agents", "skills")):
            with self.subTest(local_kind=local_kind):
                name = "alpha" if local_kind == "skills" else "bravo"
                local_file = f"{name}/SKILL.md" if local_kind == "skills" else f"{name}.md"
                external_file = f"{name}/SKILL.md" if external_kind == "skills" else f"{name}.md"
                self.write(self.checkout, f"plugins/whetstone/{local_kind}/ia-{local_file}")
                repo = self.root / name
                self.write(repo, f"{external_kind}/{external_file}")
                (repo / ".git").mkdir()
                output = self.root / f"{name}.md"
                for args in ((repo,), ("--report-only",)):
                    result = self.run_cli("--type", external_kind, "--output", output, *args)
                    report = output.read_text(encoding="utf-8")
                    self.assertIn(f"| {external_kind[:-1]} | {name} |", report)
                    self.assertIn("Gaps: 1 unmatched external components", result.stdout)

    def test_same_kind_prefixed_name_is_not_reported_as_gap(self):
        for kind in ("skills", "agents"):
            with self.subTest(kind=kind):
                name = "same-" + kind
                relative = f"{name}/SKILL.md" if kind == "skills" else f"{name}.md"
                self.write(self.checkout, f"plugins/whetstone/{kind}/ia-{relative}")
                repo = self.root / name
                self.write(repo, f"{kind}/{relative}")
                (repo / ".git").mkdir()
                output = self.root / f"{name}.md"
                result = self.run_cli("--type", kind, "--output", output, repo)
                self.assertIn("Gaps: 0 unmatched external components", result.stdout)
                self.assertIn(f"| ia-{name} | {name} |", output.read_text(encoding="utf-8"))

    def test_distinct_same_name_overlaps_survive_report_deduplication(self):
        layouts = (
            ("cross-kind", ("skills/ia-review/SKILL.md", "agents/ia-review.md"),
             ("skills/review/SKILL.md", "agents/review.md"), 2),
            ("external-paths", ("agents/ia-review.md",),
             ("agents/quality/review.md", "agents/security/review.md"), 2),
            ("local-paths", ("agents/quality/ia-review.md", "agents/security/ia-review.md"),
             ("agents/review.md",), 2),
        )
        for name, local_paths, external_paths, expected_count in layouts:
            with self.subTest(layout=name):
                # Isolate each layout while retaining the CLI's real scanner.
                plugin = self.checkout / "plugins/whetstone"
                shutil.rmtree(plugin)
                repo = self.root / name
                (repo / ".git").mkdir(parents=True)
                for index, relative in enumerate(local_paths):
                    self.write(plugin, relative, "# Review\n" * (index + 2))
                for index, relative in enumerate(external_paths):
                    self.write(repo, relative, "# Review\n" * (index + 4))
                output = self.root / f"{name}.md"
                for args in ((repo,), ("--report-only",)):
                    self.run_cli("--output", output, *args)
                    report = output.read_text(encoding="utf-8")
                    table = report.split("## Overlapping Components", 1)[1].split(
                        "### High-Similarity", 1)[0]
                    rows = [line for line in table.splitlines()
                            if line.startswith("| ia-review | review |")]
                    self.assertEqual(len(rows), expected_count, report)
                    self.assertEqual(len(set(rows)), expected_count, report)
                    self.assertIn(f"## Overlapping Components ({expected_count} matches)", report)
                    self.assertIn(f"- Overlapping matches: {expected_count}", report)

    def test_repeated_repository_keeps_report_match_counts_consistent(self):
        self.write(self.checkout, "plugins/whetstone/agents/ia-review.md", "# Review\n")
        repo = self.root / "repeated"
        self.write(repo, "agents/review.md", "# Review\n")
        (repo / ".git").mkdir()
        output = self.root / "repeated.md"
        for args in ((repo, repo), ("--report-only",)):
            self.run_cli("--output", output, *args)
            report = output.read_text(encoding="utf-8")
            self.assertIn("## Overlapping Components (1 matches)", report)
            self.assertIn("- Overlapping matches: 1", report)
            self.assertIn("- High-similarity (>=0.50): 1", report)
            self.assertEqual(report.count("| ia-review | review |"), 1)
            self.assertEqual(report.count("- **ia-review** vs **review**"), 1)

    def test_duplicate_repository_paths_are_scanned_once(self):
        parent = self.root / "repos"
        repo = self.make_agents_repo("repos/agent-only")
        alias = self.root / "alias"
        alias.symlink_to(repo, target_is_directory=True)
        (parent / "linked").symlink_to(repo, target_is_directory=True)
        output = self.root / "comparison.md"
        for paths in ((repo, repo), (repo, alias), (parent, repo)):
            with self.subTest(paths=paths):
                result = self.run_cli("--output", output, *paths)
                self.assertEqual(result.stderr.count("Scanning agent-only..."), 1)
                self.assertIn("External: 0 skills, 2 agents", result.stdout)
                self.assertIn("Gaps: 2 unmatched external components", result.stdout)
                cache = self.checkout / ".compare-cache/external.json"
                self.assertEqual(len(json.loads(cache.read_text())["components"]), 2)
                for mode in (("--report-only",), paths):
                    catalog = self.run_cli("--catalog", *mode)
                    self.assertEqual(catalog.stdout.count("[A] agent-only/reviewer"), 1)
                    self.assertEqual(catalog.stdout.count("[A] agent-only/tester"), 1)
                report = self.run_cli("--report-only", "--output", output)
                self.assertIn("Gaps: 2 unmatched external components", report.stdout)
                self.assertIn("## Unmatched External Components (2 items)",
                              output.read_text())

    def test_distinct_repositories_with_same_name_are_not_deduplicated(self):
        first = self.make_agents_repo("first/shared")
        second = self.make_agents_repo("second/shared")
        result = self.run_cli("--catalog", first, second)
        self.assertEqual(result.stdout.count("[A] shared/reviewer"), 2)
        self.assertEqual(result.stdout.count("[A] shared/tester"), 2)
        cache = self.checkout / ".compare-cache/external.json"
        self.assertEqual(len(json.loads(cache.read_text())["components"]), 4)

    def test_same_named_repositories_keep_all_report_matches(self):
        for kind, relative in (("agents", "review.md"), ("skills", "review/SKILL.md")):
            # Keep each layout isolated; matching component paths and display
            # names must not collapse two different repository roots.
            shutil.rmtree(self.checkout / "plugins/whetstone")
            self.write(self.checkout, f"plugins/whetstone/{kind}/ia-{relative}", "# Review\n")
            first = self.root / kind / "first/shared"
            second = self.root / kind / "second/shared"
            output = self.root / "shared.md"
            for same_content in (False, True):
                self.write(first, f"{kind}/{relative}", "# Review\n" * 2)
                self.write(second, f"{kind}/{relative}", "# Review\n" * (2 if same_content else 3))
                for selection in (None, "skills", "agents"):
                    options = ("--type", selection) if selection else ()
                    count = 2 if selection in (None, kind) else 0
                    for args in ((first, second), ("--report-only",)):
                        with self.subTest(kind=kind, same_content=same_content,
                                          selection=selection, mode=args):
                            result = self.run_cli(*options, "--output", output, *args)
                            report = output.read_text(encoding="utf-8")
                            # The CLI summary remains an unfiltered scan summary.
                            self.assertIn("Overlaps: 2 total, 2 high-similarity", result.stdout)
                            self.assertIn(f"## Overlapping Components ({count} matches)", report)
                            self.assertIn(f"- Overlapping matches: {count}", report)
                            self.assertIn(f"- High-similarity (>=0.50): {count}", report)
                            self.assertEqual(report.count("| ia-review | review | shared |"), count)
                            self.assertEqual(report.count("- **ia-review** vs **review** (shared)"), count)
                            if count:
                                self.assertIn("| ia-review | review | shared | 1.00 | 1 | 2 | 2.0x |", report)
                                if not same_content:
                                    self.assertIn("| ia-review | review | shared | 1.00 | 1 | 3 | 3.0x |", report)

    def test_direct_agents_repository_is_cataloged(self):
        repo = self.make_agents_repo()
        result = self.run_cli("--catalog", repo)
        self.assertIn("[A] agent-only/reviewer (4 lines)", result.stdout)
        self.assertIn("[A] agent-only/tester (4 lines)", result.stdout)
        catalog = json.loads((self.checkout / ".compare-cache/external.json").read_text())["components"]
        self.assertEqual(
            {(c["repo"], c["kind"], c["path"]) for c in catalog},
            {("agent-only", "agent", "agents/reviewer.md"),
             ("agent-only", "agent", "agents/quality/tester.md")},
        )

    def test_direct_agents_repository_appears_in_report(self):
        repo = self.make_agents_repo()
        output = self.root / "comparison.md"
        result = self.run_cli("--type", "agents", "--output", output, repo)
        report = output.read_text(encoding="utf-8")
        self.assertIn("- **agent-only**: 0 skills, 2 agents", report)
        self.assertIn("| agent | reviewer | 4 | Review changes. |", report)
        self.assertIn("| agent | tester | 4 | Review changes. |", report)
        self.assertIn("External: 0 skills, 2 agents", result.stdout)

    def test_direct_agent_archives_survive_catalog_cache_and_report(self):
        for name, paths in (
            ("archive", ("agents/reviewer.md", "agents/quality/tester.md")),
            ("nested-archive", ("agents/quality/reviewer.md",)),
        ):
            with self.subTest(layout=name):
                repo = self.root / name
                for path in paths:
                    self.write(repo, path)
                expected = {(name, "agent", path) for path in paths}
                output = self.root / f"{name}.md"
                for args in ((repo,), ("--report-only",)):
                    self.run_cli("--catalog", *args)
                    catalog = json.loads((self.checkout / ".compare-cache/external.json").read_text())["components"]
                    self.assertEqual({(c["repo"], c["kind"], c["path"]) for c in catalog}, expected)
                    result = self.run_cli("--type", "agents", "--output", output, *args)
                    self.assertIn(f"External: 0 skills, {len(paths)} agents", result.stdout)
                    self.assertIn(f"- **{name}**: 0 skills, {len(paths)} agents", output.read_text())

    def test_versioned_repository_keeps_agents_named_subgroup(self):
        for marker in ("directory", "file"):
            with self.subTest(marker=marker):
                repo = self.root / marker
                self.write(repo, "agents/agents/reviewer.md")
                if marker == "directory":
                    (repo / ".git").mkdir()
                else:
                    self.write(repo, ".git", "gitdir: ../main/.git/worktrees/agents\n")
                result = self.run_cli("--catalog", repo)
                self.assertEqual(result.stdout, f"[A] {marker}/reviewer (4 lines)\n    Review changes.\n")

    def test_direct_repository_with_only_nested_agents_is_cataloged(self):
        repo = self.root / "nested-agents"
        self.write(repo, "agents/quality/reviewer.md")
        (repo / ".git").mkdir()
        result = self.run_cli("--catalog", repo)
        self.assertIn("[A] nested-agents/reviewer (4 lines)", result.stdout)

    def test_direct_agents_worktree_is_cataloged(self):
        repo = self.make_agents_repo(versioned=False)
        self.write(repo, ".git", "gitdir: ../main/.git/worktrees/agent-only\n")
        result = self.run_cli("--catalog", repo)
        self.assertIn("[A] agent-only/reviewer (4 lines)", result.stdout)
        self.assertIn("[A] agent-only/tester (4 lines)", result.stdout)

    def test_parent_directory_keeps_discovering_repositories(self):
        parent = self.root / "repos"
        agents = self.make_agents_repo("repos/agents")
        skills = parent / "skills-only"
        self.write(skills, "skills/build/SKILL.md")
        for repo in (agents, skills):
            (repo / ".git").mkdir(exist_ok=True)
        result = self.run_cli("--catalog", parent)
        self.assertIn("[A] agents/reviewer (4 lines)", result.stdout)
        self.assertIn("[A] agents/tester (4 lines)", result.stdout)
        self.assertIn("[S] skills-only/build (4 lines)", result.stdout)

    def test_archive_parent_keeps_agents_and_sibling_repository(self):
        parent = self.root / "archives"
        self.make_agents_repo("archives/agents", versioned=False)
        self.write(parent, "skills-only/skills/build/SKILL.md")
        result = self.run_cli("--catalog", parent)
        self.assertIn("[A] agents/reviewer (4 lines)", result.stdout)
        self.assertIn("[A] agents/tester (4 lines)", result.stdout)
        self.assertIn("[S] skills-only/build (4 lines)", result.stdout)
        catalog = json.loads((self.checkout / ".compare-cache/external.json").read_text())["components"]
        self.assertEqual(
            {(c["repo"], c["kind"], c["path"]) for c in catalog},
            {("agents", "agent", "agents/reviewer.md"),
             ("agents", "agent", "agents/quality/tester.md"),
             ("skills-only", "skill", "skills/build/SKILL.md")},
        )

    def test_existing_single_repository_layouts_are_cataloged(self):
        for name, relative, expected in (
            ("skills-only", "skills/build/SKILL.md", "[S] skills-only/build"),
            ("categorized", "categories/quality/reviewer.md", "[A] categorized/quality/reviewer"),
            ("plugin", "plugins/example/agents/reviewer.md", "[A] plugin/example/reviewer"),
        ):
            with self.subTest(layout=name):
                repo = self.root / name
                self.write(repo, relative)
                if name == "plugin":
                    self.write(repo, "plugins/example/.claude-plugin/plugin.json", "{}\n")
                self.assertIn(expected + " (4 lines)", self.run_cli("--catalog", repo).stdout)

    def test_category_readme_is_not_cataloged_as_an_agent(self):
        repo = self.root / "categorized"
        self.write(repo, "categories/quality/README.md", "# Quality agents\n")
        self.write(repo, "categories/quality/reviewer.md")
        self.assertEqual(self.run_cli("--catalog", repo).stdout,
                         "[A] categorized/quality/reviewer (4 lines)\n    Review changes.\n")

    def test_plugin_content_without_manifest_is_cataloged(self):
        for kind, path, name in (
            ("skill", "plugins/example/skills/build/SKILL.md", "build"),
            ("agent", "plugins/example/agents/nested/reviewer.md", "reviewer"),
        ):
            repo = self.root / kind
            self.write(repo, path)
            output = self.root / f"{kind}.md"
            for args in ((repo,), ("--report-only",)):
                with self.subTest(kind=kind, args=args):
                    self.run_cli("--output", output, *args)
                    catalog = json.loads((self.checkout / ".compare-cache/external.json").read_text())["components"]
                    self.assertEqual(
                        [(c["repo"], c["kind"], c["name"], c["path"]) for c in catalog],
                        [(f"{kind}/example", kind, name, path)],
                    )
                    self.assertNotIn("layout not recognized", output.read_text())

    def test_archive_parent_with_repository_named_agents_uses_child_layout(self):
        for layout, path, expected in (
            ("agents", "agents/quality/reviewer.md", "[A] agents/reviewer"),
            ("skills", "skills/build/SKILL.md", "[S] agents/build"),
            ("plugin", "plugins/example/agents/reviewer.md", "[A] agents/example/reviewer"),
            ("categories", "categories/quality/reviewer.md", "[A] agents/quality/reviewer"),
        ):
            with self.subTest(layout=layout):
                parent = self.root / layout
                self.write(parent / "agents", path)
                if layout == "plugin":
                    self.write(parent / "agents", "plugins/example/.claude-plugin/plugin.json", "{}\n")
                for sibling in (False, True):
                    with self.subTest(sibling=sibling):
                        if sibling:
                            self.write(parent, "other/skills/build/SKILL.md")
                        result = self.run_cli("--catalog", parent)
                        entries = [line for line in result.stdout.splitlines() if line.startswith("[")]
                        wanted = [expected + " (4 lines)"]
                        if sibling:
                            wanted.append("[S] other/build (4 lines)")
                        self.assertEqual(entries, wanted)

    def test_empty_agents_directory_does_not_hide_child_repositories(self):
        parent = self.root / "repos"
        (parent / "agents").mkdir(parents=True)
        (parent / ".git").mkdir()
        self.write(parent, "skills-only/skills/build/SKILL.md")
        result = self.run_cli("--catalog", parent)
        self.assertIn("[S] skills-only/build (4 lines)", result.stdout)

    def test_mixed_archive_collection_does_not_catalog_repository_readme_as_agent(self):
        for marker in ("archive", "directory", "file"):
            with self.subTest(marker=marker):
                parent = self.root / marker
                self.write(parent, "agents/README.md", "# Unsupported repository\n")
                self.write(parent, "skills-only/skills/build/SKILL.md")
                if marker == "directory":
                    (parent / "agents/.git").mkdir()
                elif marker == "file":
                    self.write(parent, "agents/.git", "gitdir: ../../main/.git/worktrees/agents\n")
                output = self.root / f"{marker}.md"
                for args in ((parent,), ("--report-only",)):
                    result = self.run_cli("--catalog", *args)
                    self.assertEqual(result.stdout, "[S] skills-only/build (4 lines)\n    Review changes.\n")
                    catalog = json.loads((self.checkout / ".compare-cache/external.json").read_text())["components"]
                    self.assertEqual(
                        {(c["repo"], c["kind"], c["path"]) for c in catalog},
                        {("skills-only", "skill", "skills/build/SKILL.md")},
                    )
                    result = self.run_cli("--output", output, *args)
                    report = output.read_text()
                    self.assertIn("External: 1 skills, 0 agents", result.stdout)
                    self.assertIn("- **skills-only**: 1 skills, 0 agents", report)
                    self.assertNotIn("| agent | README |", report)
                    if args == (parent,):
                        self.assertIn("layout not recognized", report)

    def test_agent_only_archive_discovery_respects_sibling_repository_layouts(self):
        for layout, path, expected in (
            ("agents", "agents/reviewer.md", "[A] other/reviewer"),
            ("skills", "skills/build/SKILL.md", "[S] other/build"),
            ("plugin", "plugins/example/agents/reviewer.md", "[A] other/example/reviewer"),
            ("categories", "categories/quality/reviewer.md", "[A] other/quality/reviewer"),
        ):
            with self.subTest(layout=layout):
                parent = self.root / layout
                self.write(parent, "agents/README.md", "# Unsupported repository\n")
                self.write(parent / "other", path)
                if layout == "plugin":
                    self.write(parent / "other", "plugins/example/.claude-plugin/plugin.json", "{}\n")
                self.assertEqual(self.run_cli("--catalog", parent).stdout,
                                 expected + " (4 lines)\n    Review changes.\n")

    def test_direct_repository_git_marker_overrides_sibling_layout_hint(self):
        for marker in ("directory", "file"):
            with self.subTest(marker=marker):
                repo = self.root / marker
                self.write(repo, "agents/README.md")
                self.write(repo, "examples/skills/build/SKILL.md")
                if marker == "directory":
                    (repo / ".git").mkdir()
                else:
                    self.write(repo, ".git", "gitdir: ../main/.git/worktrees/example\n")
                self.assertEqual(self.run_cli("--catalog", repo).stdout,
                                 f"[A] {marker}/README (4 lines)\n    Review changes.\n")

    def test_direct_agent_archive_keeps_agents_with_bundled_example_repository(self):
        repo = self.root / "archive"
        self.write(repo, "agents/quality/reviewer.md")
        self.write(repo, "agents/README.md", "# Agents\n")
        self.write(repo, "examples/skills/build/SKILL.md")
        self.assertEqual(self.run_cli("--catalog", repo).stdout,
                         "[A] archive/README (1 lines)\n"
                         "[A] archive/reviewer (4 lines)\n    Review changes.\n"
                         "[S] examples/build (4 lines)\n    Review changes.\n")

    def test_real_parent_agents_keep_each_supported_sibling_layout(self):
        for layout, path, sibling_repo, kind, name in (
            ("agents", "agents/tester.md", "other", "agent", "tester"),
            ("skills", "skills/build/SKILL.md", "other", "skill", "build"),
            ("plugin", "plugins/example/agents/tester.md", "other/example", "agent", "tester"),
            ("categories", "categories/quality/tester.md", "other/quality", "agent", "tester"),
        ):
            for marker in ("archive", "directory", "file"):
                with self.subTest(layout=layout, marker=marker):
                    parent = self.root / f"{layout}-{marker}"
                    self.write(parent, "agents/flat.md")
                    self.write(parent / "other", path)
                    if layout == "plugin":
                        self.write(parent / "other", "plugins/example/.claude-plugin/plugin.json", "{}\n")
                    if marker == "directory":
                        (parent / "other/.git").mkdir()
                    elif marker == "file":
                        self.write(parent, "other/.git", "gitdir: ../../main/.git/worktrees/other\n")
                    expected = {(parent.name, "agent", "flat"), (sibling_repo, kind, name)}
                    output = self.root / "mixed.md"
                    for args in ((parent,), ("--report-only",)):
                        self.run_cli("--catalog", *args)
                        catalog = json.loads((self.checkout / ".compare-cache/external.json").read_text())["components"]
                        self.assertEqual({(c["repo"], c["kind"], c["name"]) for c in catalog}, expected)
                        result = self.run_cli("--output", output, *args)
                        skills = int(kind == "skill")
                        self.assertIn(f"External: {skills} skills, {2 - skills} agents", result.stdout)
                        report = output.read_text()
                        self.assertIn(f"- **{parent.name}**: 0 skills, 1 agents", report)
                        self.assertIn(f"- **other**: {skills} skills, {1 - skills} agents", report)

    def test_ambiguous_archive_siblings_are_filtered_and_deduplicated(self):
        parent = self.root / "archive"
        self.write(parent, "agents/flat.md")
        self.write(parent, "other/skills/build/SKILL.md")
        self.write(parent, ".hidden/skills/private/SKILL.md")
        self.write(parent, "unsupported/README.md")
        (parent / "linked").symlink_to(parent / "other", target_is_directory=True)
        result = self.run_cli("--catalog", "--type", "skills", parent, parent / "other")
        self.assertEqual(result.stdout, "[S] linked/build (4 lines)\n    Review changes.\n")
        catalog = json.loads((self.checkout / ".compare-cache/external.json").read_text())["components"]
        self.assertEqual({(c["kind"], c["name"]) for c in catalog},
                         {("agent", "flat"), ("skill", "build")})
        self.assertEqual(len(catalog), 2)
        self.assertEqual(self.run_cli("--catalog", "--type", "agents", "--report-only").stdout,
                         "[A] archive/flat (4 lines)\n    Review changes.\n")

    def test_versioned_parent_real_agents_do_not_scan_bundled_sibling_layouts(self):
        for marker in ("directory", "file"):
            with self.subTest(marker=marker):
                parent = self.root / marker
                self.write(parent, "agents/flat.md")
                self.write(parent, "other/skills/build/SKILL.md")
                if marker == "directory":
                    (parent / ".git").mkdir()
                else:
                    self.write(parent, ".git", "gitdir: ../main/.git/worktrees/parent\n")
                self.assertEqual(self.run_cli("--catalog", parent).stdout,
                                 f"[A] {marker}/flat (4 lines)\n    Review changes.\n")

    def test_direct_checkout_with_multiple_bundled_repositories(self):
        for marker in ("directory", "file"):
            with self.subTest(marker=marker):
                repo = self.root / marker
                self.write(repo, "agents/reviewer.md")
                self.write(repo, "skills/verify/SKILL.md")
                for child in ("example-one", "example-two"):
                    self.write(repo / child, "skills/sample/SKILL.md")
                    (repo / child / ".git").mkdir()
                if marker == "directory":
                    (repo / ".git").mkdir()
                else:
                    self.write(repo, ".git", "gitdir: ../main/.git/worktrees/parent\n")

                for mode in ((repo,), ("--report-only",)):
                    result = self.run_cli("--catalog", *mode)
                    self.assertEqual(
                        result.stdout,
                        f"[A] {marker}/reviewer (4 lines)\n    Review changes.\n"
                        f"[S] {marker}/verify (4 lines)\n    Review changes.\n",
                    )

    def test_parent_non_agent_layout_keeps_direct_repository_interpretation(self):
        for layout, path, expected in (
            ("skills", "skills/build/SKILL.md", {("archive", "skill", "build")}),
            ("plugin", "plugins/example/agents/tester.md", {("archive/example", "agent", "tester")}),
            ("categories", "categories/agents/tester.md", {("archive/agents", "agent", "tester")}),
            ("manifest", ".claude-plugin/plugin.json", set()),
        ):
            with self.subTest(layout=layout):
                parent = self.root / layout / "archive"
                self.write(parent, "agents/flat.md")
                self.write(parent, path)
                if layout == "plugin":
                    self.write(parent, "plugins/example/.claude-plugin/plugin.json", "{}\n")
                self.write(parent, "other/skills/example/SKILL.md")
                for args in ((parent,), ("--report-only",)):
                    self.run_cli("--catalog", *args)
                    catalog = json.loads((self.checkout / ".compare-cache/external.json").read_text())["components"]
                    self.assertEqual({(c["repo"], c["kind"], c["name"]) for c in catalog},
                                     expected | {("archive", "agent", "flat")})
                    self.assertEqual(len(catalog), len(expected) + 1)

    def test_child_git_marker_identifies_unsupported_repository_without_siblings(self):
        for marker in ("directory", "file"):
            with self.subTest(marker=marker):
                parent = self.root / marker
                self.write(parent, "agents/README.md", "# Unsupported repository\n")
                self.write(parent, "agents/reviewer.md")
                if marker == "directory":
                    (parent / "agents/.git").mkdir()
                else:
                    self.write(parent, "agents/.git", "gitdir: ../../main/.git/worktrees/agents\n")
                self.assertEqual(self.run_cli("--catalog", parent).stdout, "")
                output = self.root / f"{marker}.md"
                result = self.run_cli("--output", output, parent)
                self.assertIn("External: 0 skills, 0 agents", result.stdout)
                self.assertIn("- **agents**: 0 components (layout not recognized)", output.read_text())

    def test_hidden_sibling_layout_does_not_hide_direct_agent_archive(self):
        repo = self.root / "archive"
        self.write(repo, "agents/README.md")
        self.write(repo, ".examples/skills/build/SKILL.md")
        self.assertEqual(self.run_cli("--catalog", repo).stdout,
                         "[A] archive/README (4 lines)\n    Review changes.\n")

    def test_non_agent_entries_do_not_hide_child_repositories(self):
        parent = self.root / "repos"
        (parent / "agents/folder.md").mkdir(parents=True)
        (parent / ".git").mkdir()
        self.write(parent, "agents/notes.txt", "Notes\n")
        self.write(parent, "skills-only/skills/build/SKILL.md")
        result = self.run_cli("--catalog", parent)
        self.assertIn("[S] skills-only/build (4 lines)", result.stdout)


if __name__ == "__main__":
    unittest.main()

