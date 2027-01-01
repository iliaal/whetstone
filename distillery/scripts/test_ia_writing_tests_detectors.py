import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from textwrap import indent


SCRIPTS = Path(__file__).resolve().parents[2] / "plugins" / "whetstone" / "skills" / "ia-writing-tests" / "scripts"


class DetectorCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True, capture_output=True)

    def write(self, name, source):
        path = self.root / name
        path.write_text(source, encoding="utf-8")
        return path

    def run_detector(self, script, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script), *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_bare_javascript_throws_are_candidates(self):
        self.write(
            "test.js",
            'test("sync", () => { expect(() => run()).toThrow(); });\n'
            'test("spaced", () => { expect(() => run()).toThrow( ); });\n'
            'test("async", async () => { await expect(run()).rejects.toThrow(); });\n',
        )
        result = self.run_detector("weak_negatives.py", "test.js")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.count("[bare-throw]"), 3, result.stdout)

    def test_explicit_javascript_error_expectations_are_retained(self):
        self.write(
            "test.js",
            'test("message", () => { expect(() => run()).toThrow("bad input"); });\n'
            'test("type", () => { expect(() => run()).toThrow(SpecificError); });\n'
            'test("regex", () => { expect(() => run()).toThrow(/bad input/); });\n',
        )
        result = self.run_detector("weak_negatives.py", "test.js")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("[bare-throw]", result.stdout)

    def weak_rows(self, name, source):
        """(line, kind, test) of each weak_negatives hit in one file."""
        self.write(name, source)
        result = self.run_detector("weak_negatives.py", name)
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = re.findall(r"^[^:\n]+:(\d+)  \[([\w-]+)\]  (.+?)  -- ", result.stdout, re.MULTILINE)
        return [(int(line), kind, test) for line, kind, test in rows]

    def test_unittest_status_comparisons_ignore_failure_diagnostics(self):
        cases = [
            ("self.assertEqual(result.returncode, 2)", True),
            ("self.assertEqual(2, result.returncode, 'wrong guard refused')", True),
            ("self.assertEqual(response.status_code, 403, msg='expected the auth guard')", True),
            ("self.assertEqual(second=404, first=response.status_code, msg='not found')", True),
            ("self.assertNotEqual(result.returncode, 0, result.stderr)", True),
            ("self.assertNotEqual(0, result.exit_code, msg='expected refusal')", True),
            ("self.assertNotEqual(first=0, second=rc)", True),
            ("self.assertEqual(result.returncode, 0)", False),
            ("self.assertEqual(response.status_code, 200)", False),
            ("self.assertNotEqual(response.status_code, 0)", False),
            ("self.assertNotEqual(result.returncode, 1)", False),
            ("self.assertEqual(result.returncode, True)", False),
            ("self.assertEqual(result.returncode, 2, second=2)", False),
            ("self.assertEqual(result.returncode, typo=2)", False),
            ("self.assertEqual(result.returncode, 2, typo=3)", False),
            ("self.assertEqual(result.returncode)", False),
            ("self.assertEqual(result.returncode, 2, 'msg', 'extra')", False),
            ("self.assertEqual(result.returncode, 2, *messages)", False),
            ("self.assertEqual(*operands)", False),
            ("self.assertEqual(result.returncode, **operands)", False),
            ("other.assertEqual(result.returncode, 2)", False),
            ("assertEqual(result.returncode, 2)", False),
        ]
        for statement, weak in cases:
            with self.subTest(statement=statement):
                source = f"class Tests:\n    def test_refusal(self):\n        {statement}\n"
                self.assertEqual(self.weak_rows("test.py", source),
                                 [(3, "status-only", "test_refusal")] if weak else [])

    def test_unittest_status_comparisons_keep_real_detail_and_neighbor_boundaries(self):
        cases = [
            ("self.assertIn('bad', result.stderr)", False),
            ("self.assertEqual(result.stderr, 'bad')", False),
            ("self.assertRegex(text=result.stderr, expected_regex='bad')", False),
            ("self.assertNotRegex(result.stderr, 'bad')", False),
            ("self.assertNotIn('bad', result.stderr)", False),
            ("self.assertTrue(result.stderr.startswith('bad'))", False),
            ("self.assertFalse(result.stderr.startswith('bad'))", False),
            ("assert 'bad' in result.stderr", False),
            ("self.assertEqual(1, 1, 'a diagnostic is not refusal evidence')", True),
            ("self.assertTrue(True, msg='a diagnostic is not refusal evidence')", True),
            ("self.assertEqual(result.returncode, 0, msg='prior success')", True),
            ("self.assertIn(1, [1], msg='a diagnostic is not refusal evidence')", True),
        ]
        for statement, weak in cases:
            with self.subTest(statement=statement):
                source = ("class Tests:\n    def test_refusal(self):\n"
                          "        self.assertEqual(result.returncode, 2, 'expected failure')\n"
                          f"        {statement}\n"
                          "    def test_detailed(self):\n"
                          "        self.assertEqual(result.returncode, 2)\n"
                          "        self.assertIn('bad', result.stderr)\n")
                self.assertEqual(self.weak_rows("test.py", source),
                                 [(3, "status-only", "test_refusal")] if weak else [])

    def test_unittest_status_does_not_replace_preexisting_native_assert_location(self):
        source = ("def test_native(self):\n"
                  "    self.assertEqual(result.returncode, 2)\n"
                  "    assert result.returncode != 0\n"
                  "async def test_async(self):\n"
                  "    if True:\n"
                  "        self.assertNotEqual(result.returncode, 0)\n")
        self.assertEqual(self.weak_rows("test.py", source),
                         [(3, "status-only", "test_native"), (6, "status-only", "test_async")])

    def test_pest_hits_name_the_line_of_the_test(self):
        body = "function () { $this->get('/x')->assertForbidden(); });\n"
        source = f"<?php\n\nit('a', {body}\n\n    test('b', {body}\t\r\nit('c', {body}"
        self.assertEqual(
            self.weak_rows("ATest.php", source),
            [(3, "status-only", "a"), (6, "status-only", "b"), (8, "status-only", "c")],
        )

    def test_javascript_table_tests_are_scanned_on_their_own(self):
        """A table test is a candidate, and its detail check does not hide the test above it."""
        for call in ("test.each", "test.for", "it.for"):
            with self.subTest(call=call):
                source = (
                    'test("a", () => { expect(res.status).toBe(400); });\n'
                    f'{call}([1, 2])("b", (n) => {{ expect(() => run(n)).toThrow("bad input"); }});\n'
                    f'{call}([1, 2])("c", (n) => {{ expect(() => run(n)).toThrow(); }});\n'
                )
                self.assertEqual(self.weak_rows("test.js", source), [(1, "status-only", "a"), (3, "bare-throw", "c")])

    def test_javascript_modified_tests_are_scanned_on_their_own(self):
        for call in ("it.skip", "it.fails", "test.failing", "it.concurrent.only", "it.skip.each([1])"):
            with self.subTest(call=call):
                source = (
                    'it("denies", () => { expect(res.status).toBe(403); });\n'
                    f'{call}("other", () => {{ expect(res.body.message).toBe("x"); }});\n'
                )
                self.assertEqual(self.weak_rows("test.js", source), [(1, "status-only", "denies")])

    def test_negated_refusals_are_not_candidates(self):
        for name, line, kind in (
            ("test.js", 'test("ok", () => { expect(() => parse("ok"))@.toThrow(); });\n', "bare-throw"),
            ("test.rs", '#[test] fn ok() { assert!(@parse("ok").is_err()); }\n', "status-only"),
            ("test.rs", '#[test] fn ok() { assert!(@matches!(parse("ok"), Err(_))); }\n', "status-only"),
        ):
            with self.subTest(line=line):
                negation = ".not" if name == "test.js" else "!"
                self.assertEqual(self.weak_rows(name, line.replace("@", negation)), [])
                self.assertEqual(self.weak_rows(name, line.replace("@", "")), [(1, kind, "ok")])

    def test_http_success_in_a_code_attribute_is_not_a_refusal(self):
        for value, count in ((200, 0), (302, 0), (403, 1), (500, 1), (2, 1)):
            with self.subTest(value=value):
                rows = self.weak_rows("test_a.py", f"def test_a():\n    assert response.code == {value}\n")
                self.assertEqual(rows, [(2, "status-only", "test_a")] * count)

    def test_python_refusal_named_outside_the_raises_block_is_not_bare(self):
        for refusal in ('with pytest.raises(SystemExit): main(["--bad"])', 'pytest.raises(SystemExit, main, ["--bad"])'):
            for check, count in (
                ('assert "unknown option" in capsys.readouterr().err', 0),
                ("assert calls == 1", 1),
                ('assert reply.body == b"Hello world!"', 1),
                ('self.assertEqual(it.index, None, "bad nil index")', 1),
                ('self.assertIn("unknown option", out)', 0),
            ):
                with self.subTest(refusal=refusal, check=check):
                    source = f"def test_a(capsys):\n    {refusal}\n    {check}\n"
                    self.assertEqual(self.weak_rows("test_a.py", source), [(2, "bare-throw", "test_a")] * count)
        # Text in or above the block belongs to the call that refuses or to another check.
        source = 'def test_a():\n    assert_valid("good input")\n    with pytest.raises(ValueError):\n        reject("bad input")\n'
        self.assertEqual(self.weak_rows("test_a.py", source), [(3, "bare-throw", "test_a")])

    def test_generic_python_raises_forms_are_candidates(self):
        for statement, count in (
            ("with pytest.raises(ValueError): f()", 1),
            ("with pytest.raises((KeyError, ValueError)): f()", 1),
            ("with pytest.raises((AppError, (OtherError, builtins.ValueError))): f()", 1),
            ("with pytest.raises((AppError, OtherError)): f()", 0),
            ("with pytest.raises((KeyError, ValueError), match='x'): f()", 0),
            ("pytest.raises(ValueError, f)", 1),
            ("raises((AppError, ValueError), f, 1)", 1),
            ("pytest.raises(ValueError, f, match='x')", 1),
            ("pytest.raises(AppError, f)", 0),
            ("pytest.raises(ValueError)", 0),
            ("pytest.raises(ValueError, f).match('x')", 0),
            ("error = pytest.raises(ValueError, f)", 0),
            ("with self.assertRaises(ValueError): f()", 1),
            ("with self.assertRaises(AppError): f()", 0),
            ("with self.assertRaisesRegex(ValueError, 'x'): f()", 0),
            ("self.assertRaises(ValueError, f)", 1),
            ("self.assertRaisesRegex(ValueError, 'x', f)", 0),
            ("self.assertRaises(ValueError)", 0),
            ("check(ValueError, f)", 0),
        ):
            with self.subTest(statement=statement):
                rows = self.weak_rows("test_a.py", f"def test_a(self):\n    {statement}\n")
                self.assertEqual(rows, [(2, "bare-throw", "test_a")] * count)
        for target, check, count in (
            ("caught", "check(caught)", 0),
            ("self.cm", "self.assertIn('x', str(self.cm.exception))", 0),
            ("seen['cm']", "check(seen['cm'])", 0),
            ("self.cm", "check(self.other, cm)", 1),
            ("self.cm", "self.cm = None", 1),
        ):
            with self.subTest(target=target, check=check):
                source = f"def test_a(self):\n    with self.assertRaises(ValueError) as {target}:\n        f()\n    {check}\n"
                self.assertEqual(self.weak_rows("test_a.py", source), [(2, "bare-throw", "test_a")] * count)

    def test_detectors_refuse_an_unknown_kind(self):
        body = "    with pytest.raises(ValueError): f()\n"
        self.write("test_a.py", f"def test_a():\n{body}\ndef test_b():\n{body}")
        for script, found, others in (
            ("weak_negatives.py", "bare-throw", ("status-only", "or-alternative", "should-panic")),
            ("duplicate_tests.py", "REDUNDANT", ("SUBSUMED", "FOLD", "PARAMETRIZE")),
        ):
            with self.subTest(script=script):
                kept = self.run_detector(script, "test_a.py", "--kind", found, "--kind", others[0])
                self.assertEqual(kept.returncode, 0, kept.stderr)
                self.assertIn(found, kept.stdout)
                for kind in others:
                    dropped = self.run_detector(script, "test_a.py", "--kind", kind)
                    self.assertEqual(dropped.returncode, 0, dropped.stderr)
                    self.assertNotIn(found, dropped.stdout)
                unknown = self.run_detector(script, "test_a.py", "--kind", f"{found}x")
                self.assertEqual((unknown.returncode, unknown.stdout), (2, ""))
                self.assertIn(f"invalid choice: '{found}x'", unknown.stderr)

    def test_duplicate_groups_are_reported_strongest_first(self):
        def test(name, *checks):
            return f"def {name}():\n    r = {name[5:-1]}('{name[5:-1]}')\n" + "".join(f"    assert {c}\n" for c in checks)

        self.write(
            "test_a.py",
            test("test_fold1", "r.a == 'one'", "r.b == 'two'") + test("test_fold2", "r.a == 'one'", "r.c == 'six'")
            + test("test_sub1", "r.a == 'one'") + test("test_sub2", "r.a == 'one'", "r.b == 'two'")
            + test("test_same1", "r.a == 'one'") + test("test_same2", "r.a == 'one'"),
        )  # fmt: skip
        result = self.run_detector("duplicate_tests.py", "test_a.py", "--json", "--jobs", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        kinds = [group["kind"] for group in json.loads(result.stdout)["groups"]]
        self.assertEqual(kinds, ["REDUNDANT", "SUBSUMED", "FOLD"])

    def test_missing_glob_and_unsupported_only_input_are_not_clean_scans(self):
        self.write("notes.txt", "test definitions are not in a supported language")
        for script in ("weak_negatives.py", "duplicate_tests.py"):
            for pattern in ("missing/*.py", "notes.txt"):
                with self.subTest(script=script, pattern=pattern):
                    result = self.run_detector(script, pattern)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("no supported files", result.stderr)

    def test_python_parse_failure_is_not_a_clean_scan(self):
        self.write("test_bad.py", "def test_broken(:\n    pass\n")
        for script in ("weak_negatives.py", "duplicate_tests.py"):
            with self.subTest(script=script):
                result = self.run_detector(script, "test_bad.py")
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("test_bad.py", result.stderr)
                self.assertIn("invalid syntax", result.stderr)

    def test_python_parser_errors_beyond_syntax_error_keep_other_findings(self):
        self.write(
            "test_valid.py",
            "def test_first():\n    result = run(1)\n    assert result.status_code == 400\n\n"
            "def test_second():\n    result = run(1)\n    assert result.status_code == 400\n",
        )
        sources = {
            # ValueError on 3.12+ (SyntaxError on 3.11): a nested format spec with `=`.
            "test_value.py": 'x = f"{C():{C():{4=}}}"\n',
            # RecursionError during AST construction on 3.11 to 3.14.
            "test_deep.py": "x = " + "1+" * 100000 + "1\n",
            # MemoryError: "Parser stack overflowed" on 3.11 to 3.14.
            "test_stack.py": "x = " + "-" * 20000 + "1\n",
        }
        for bad, source in sources.items():
            self.write(bad, source)
            for script in ("weak_negatives.py", "duplicate_tests.py"):
                with self.subTest(script=script, file=bad):
                    options = ["--json", "--jobs", "1"] if script == "duplicate_tests.py" else []
                    result = self.run_detector(script, "test_valid.py", bad, *options)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertIn(f"unparsed {bad}", result.stderr)
                    if script == "duplicate_tests.py":
                        report = json.loads(result.stdout)
                        self.assertEqual(report["counts"]["REDUNDANT"], 1)
                        self.assertEqual([row["file"] for row in report["unparsed_files"]], [bad])
                    else:
                        self.assertEqual(result.stdout.count("[status-only]"), 2, result.stdout)
            (self.root / bad).unlink()

    def test_missing_pattern_preserves_valid_findings_but_marks_input_incomplete(self):
        self.write(
            "test_valid.py",
            "def test_first():\n    result = run(1)\n    assert result.status_code == 400\n\n"
            "def test_second():\n    result = run(1)\n    assert result.status_code == 400\n",
        )
        for script in ("weak_negatives.py", "duplicate_tests.py"):
            with self.subTest(script=script):
                options = ["--json", "--jobs", "1"] if script == "duplicate_tests.py" else []
                result = self.run_detector(script, "test_valid.py", "missing/*.py", *options)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("unmatched pattern", result.stderr)
                self.assertIn("missing/*.py", result.stderr)
                if script == "duplicate_tests.py":
                    report = json.loads(result.stdout)
                    self.assertEqual(report["tests"], 2)
                    self.assertEqual(report["counts"]["REDUNDANT"], 1)
                    self.assertEqual(report["unmatched_patterns"], ["missing/*.py"])
                    self.assertFalse(report["input_complete"])
                else:
                    self.assertEqual(result.stdout.count("[status-only]"), 2, result.stdout)

    def test_matched_overlapping_patterns_scan_each_file_once(self):
        self.write("test_valid.py", "def test_refusal():\n    assert response.status_code == 400\n")
        for script in ("weak_negatives.py", "duplicate_tests.py"):
            with self.subTest(script=script):
                options = ["--json", "--jobs", "1"] if script == "duplicate_tests.py" else []
                result = self.run_detector(script, "test_valid.py", "test_*.py", *options)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("unmatched pattern (no eligible files)", result.stderr)
                if script == "duplicate_tests.py":
                    report = json.loads(result.stdout)
                    self.assertEqual(report["files"], 1)
                    self.assertEqual(report["tests"], 1)
                    self.assertEqual(report["unmatched_patterns"], [])
                    self.assertTrue(report["input_complete"])
                else:
                    self.assertEqual(result.stdout.count("[status-only]"), 1, result.stdout)

    def test_duplicate_json_keeps_partial_results_and_identifies_unparsed_file(self):
        self.write("test_bad.py", "def test_broken(:\n    pass\n")
        self.write(
            "test_good.py",
            "def test_first():\n    result = run(1)\n    assert result == 3\n\n"
            "def test_second():\n    result = run(1)\n    assert result == 3\n",
        )
        result = self.run_detector("duplicate_tests.py", "*.py", "--json", "--jobs", "2")
        self.assertEqual(result.returncode, 2, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["tests"], 2)
        self.assertEqual(report["counts"]["REDUNDANT"], 1)
        self.assertEqual([row["file"] for row in report["unparsed_files"]], ["test_bad.py"])
        self.assertFalse(report["input_complete"])

    def test_unrecognized_test_syntax_is_reported_without_a_clean_claim(self):
        self.write("test.js", 'test.runIf(ready)("case", () => expect(run(1)).toBe(2));')
        result = self.run_detector("duplicate_tests.py", "test.js", "--json", "--jobs", "1")
        self.assertEqual(result.returncode, 2, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["unrecognized_files"], ["test.js"])
        self.assertFalse(report["input_complete"])

    def test_statically_inactive_js_tests_do_not_replace_active_duplicates(self):
        body = "{ const result = run(1); expect(result).toBe(3); }"
        self.write(
            "test.js",
            f'test("active original", () => {body});\n'
            f'test.skip("skipped copy", () => {body});\n'
            f'describe.skip("disabled suite", () => {{ it("nested copy", () => {body}); }});\n'
            'test.todo("pending");\n'
            f'it("active copy", () => {body});\n',
        )
        result = self.run_detector("duplicate_tests.py", "test.js", "--json", "--jobs", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(len(report["groups"]), 1)
        group = report["groups"][0]
        self.assertEqual((group["kind"], group["match"]), ("REDUNDANT", "exact"))
        self.assertEqual([member["test"] for member in group["members"]], ["active original", "active copy"])
        self.assertEqual(
            {member["test"]: member["reason"] for member in report["inactive_tests"]},
            {"skipped copy": "skip", "nested copy": "skipped suite", "pending": "todo"},
        )

    def redundant_pairs(self, name, source):
        """Test names of each REDUNDANT group in one file, asserting that both tests were found."""
        self.write(name, source)
        result = self.run_detector("duplicate_tests.py", name, "--json", "--jobs", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["tests"], 2, source)
        return [[m["test"] for m in g["members"]] for g in report["groups"] if g["kind"] == "REDUNDANT"]

    def group_kinds(self, name, source):
        """Kinds of the groups in one file of two tests."""
        self.write(name, source)
        result = self.run_detector("duplicate_tests.py", name, "--json", "--jobs", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["tests"], 2, source)
        return [group["kind"] for group in report["groups"]]

    def test_python_setup_calls_with_keyword_arguments_keep_their_callee(self):
        def test(name, setup):
            return (f"def test_{name}(world):\n    world.start('service')\n    world.login('reader')\n    world.open('page')\n"
                    f"    {setup}\n    r = run(world)\n    assert r.text == 'all rows saved'\n")

        def kinds(one, other):
            return self.group_kinds("test_a.py", test("a", one) + test("b", other))

        self.assertEqual(kinds("write(data=build('a'))", "delete(data=build('b'))"), [])
        self.assertEqual(kinds("world.write('a', mode='x')", "world.write('b', flag='y')"), ["PARAMETRIZE"])

    def test_python_loop_else_separates_tests(self):
        for loop in ("for _ in range(3)", "while waiting()"):
            self.assert_data_source_separates(
                "test_a.py",
                "".join(f"def test_{name}():\n    {loop}:\n        poll()\n    else:\n        {mark}\n    assert ready()\n"
                        for name, mark in (("a", "@ONE@"), ("b", "@TWO@"))),
                "pytest.fail('timed out')",
                "give_up()",
            )

    def test_jsx_text_does_not_hide_later_tests(self):
        for text in ("Don't", "²"):
            with self.subTest(text=text):
                source = "".join(
                    f'it("{name}", () => {{ render(<p>{text}</p>); expect(screen.title).toBe("x"); }});\n' for name in "ab"
                )
                self.assertEqual(self.redundant_pairs("a.test.tsx", source), [["a", "b"]])

    def test_rust_should_panic_separates_tests(self):
        def test(name, marks, n):
            return f"#[test]\n{marks}fn {name}() {{ let c = Config::new({n}); c.validate(); }}\n"

        panics = "#[should_panic]\n"
        self.assertEqual(self.group_kinds("a.rs", test("a", "", 1) + test("b", panics, 0)), [])
        self.assertEqual(self.group_kinds("a.rs", test("a", panics, 1) + test("b", panics, 0)), ["PARAMETRIZE"])

    def test_pest_test_directly_after_the_open_tag_is_found(self):
        body = "function () { $r = run(1); expect($r)->toBe(2); });\n"
        self.assertEqual(self.redundant_pairs("ATest.php", f"<?php\n\ntest('a', {body}test('b', {body}"), [["a", "b"]])

    def test_typescript_return_types_do_not_hide_tests(self):
        body = "=> { const r = run(1); expect(r).toBe(2); });\n"
        for returns in (": void", ": Promise<void>"):
            with self.subTest(returns=returns):
                source = f'it("a", () {body}it("b", async (){returns} {body}'
                self.assertEqual(self.redundant_pairs("a.test.ts", source), [["a", "b"]])

    def test_javascript_names_that_are_not_locals_separate_tests(self):
        for template, one, other in (
            ("for (const x of cases) { expect(@(x)).toBe(1); }", "encode", "decode"),
            ("for (const k in cases) { expect(@(k)).toBe(1); }", "encode", "decode"),
            ("const { @ } = measure(el); expect(@).toBe(10);", "width", "height"),
            ("const { @: v } = measure(el); expect(v).toBe(10);", "width", "height"),
        ):
            source = f'it("a", () => {{ {template.replace("@", "@ONE@")} }});\nit("b", () => {{ {template.replace("@", "@TWO@")} }});\n'
            self.assert_data_source_separates("a.test.js", source, one, other)
        renamed = "".join(
            f'it("{n}", () => {{ const {{ width: {n} }} = measure(el); expect({n}).toBe(10); }});\n' for n in ("a", "b")
        )
        self.assertEqual(self.redundant_pairs("a.test.js", renamed), [["a", "b"]])

    def test_awaited_javascript_expectations_are_assertions(self):
        act = "const r = save(1);"
        check = 'await expect(r).rejects.toThrow("denied");'
        source = f'it("a", async () => {{ {act} {check} }});\nit("b", async () => {{ {act} {check} await expect(log).resolves.toBe(1); }});\n'
        self.assertEqual(self.group_kinds("a.test.js", source), ["SUBSUMED"])
        # The awaited call is the action, also with type arguments.
        source = "".join(f'it("{f}", async () => {{ await expect({f}<Row>(1)).resolves.toBe(2); }});\n' for f in ("load", "save"))
        self.assertEqual(self.group_kinds("a.test.ts", source), [])

    def assert_data_source_separates(self, name, template, one, other):
        """The template's two tests are duplicates with one data source and distinct with two."""
        for second, count in ((one, 1), (other, 0)):
            with self.subTest(first=one, second=second):
                source = template.replace("@ONE@", one).replace("@TWO@", second)
                self.assertEqual(len(self.redundant_pairs(name, source)), count, source)

    def test_python_tables_that_are_not_expanded_still_separate_tests(self):
        body = "    result = run(n)\n    assert result.ok\n"
        functions = f"import pytest\n@ONE@\ndef test_a(n):\n{body}\n@TWO@\ndef test_b(n):\n{body}"
        for one, other in (
            ("('n', SMALL)", "('n', LARGE)"),
            ("('n', rows(1))", "('n', rows(2))"),
            ("(NAMES, [1])", "(NAMES, [2])"),
            ("(*SMALL)", "(*LARGE)"),
            ("('n, m', [PAIR])", "('n, m', [OTHER])"),
            ("(argnames='n', argvalues=[1])", "(argnames='n', argvalues=[2])"),
        ):
            mark = "@pytest.mark.parametrize"
            self.assert_data_source_separates("test_fn.py", functions, mark + one, mark + other)
        method = "    def test_a(self, n):\n        result = run(n)\n        assert result.ok\n"
        self.assert_data_source_separates(
            "test_class.py",
            f"import pytest\n@pytest.mark.parametrize('n', [@ONE@])\nclass TestA:\n{method}\n"
            f"@pytest.mark.parametrize('n', [@TWO@])\nclass TestB:\n{method}",
            "1",
            "2",
        )
        self.assert_data_source_separates(
            "test_mark.py",
            f"import pytest\nclass TestA:\n    pytestmark = pytest.mark.parametrize('n', @ONE@)\n{method}\n"
            f"class TestB:\n    pytestmark = pytest.mark.parametrize('n', @TWO@)\n{method}",
            "[1]",
            "[2]",
        )

    def test_python_named_literal_tables_match_inline_expansion(self):
        pairs = [(f"payload {i}", f"result {i}") for i in range(7)]
        # Both list and tuple tables exceed the body-substitution compaction threshold.
        # Include a nested literal row and a stacked decorator; preserve the 64-case cap.
        cases = [
            ("ROWS", pairs, "'value, expected'", "value, expected", 7, ""),
            ("ROWS", tuple(pairs), "'value, expected'", "value, expected", 7, ""),
            ("ROWS: list", pairs, "'value, expected'", "value, expected", 7, ""),
            ("ROWS", [(["payload", i, {"nested": [1, 2, 3]}], f"result {i}") for i in range(7)],
             "'value, expected'", "value, expected", 7, ""),
            ("ROWS", pairs, "'value, expected'", "value, expected, flag", 14,
             "@pytest.mark.parametrize('flag', [True, False])\n"),
            ("ROWS", [(f"payload {i}", f"result {i}") for i in range(70)],
             "'value, expected'", "value, expected", 64, ""),
        ]
        for binding, rows, names, args, units, stacked in cases:
            with self.subTest(rows=len(rows), kind=type(rows).__name__, binding=binding, stacked=bool(stacked)):
                literal = repr(rows)
                template = (
                    f"import pytest\n{binding} = {literal}\n"
                    f"{stacked}@pytest.mark.slow\n"
                    f"@pytest.mark.parametrize(argnames={names}, argvalues=@TABLE@)\n"
                    f"def test_matrix({args}):\n"
                    "    result = run(value)\n"
                    "    assert result == expected\n"
                )
                reports = []
                for table in (literal, "ROWS"):
                    self.write("test_matrix.py", template.replace("@TABLE@", table))
                    result = self.run_detector("duplicate_tests.py", "test_matrix.py", "--json", "--jobs", "1")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    report = json.loads(result.stdout)
                    self.assertEqual(report["units"], units, result.stdout)
                    self.assertEqual(report["tests"], 1)
                    self.assertEqual(report["groups"], [])
                    explained = self.run_detector(
                        "duplicate_tests.py", "test_matrix.py", "--explain", "test_matrix", "--jobs", "1"
                    )
                    self.assertEqual(explained.returncode, 0, explained.stderr)
                    reports.append((report, explained.stdout))
                self.assertEqual(reports[0], reports[1])

    def test_python_named_literal_table_shared_by_partitioned_functions(self):
        rows = [f"payload {i}" for i in range(15)]
        source = (
            f"import pytest\nROWS = {rows!r}\n"
            "@pytest.mark.parametrize('value', ROWS)\n"
            "def test_first(value):\n    assert run(value) == 'first'\n"
            "@pytest.mark.parametrize('value', ROWS)\n"
            "def test_second(value):\n    assert run(value) == 'second'\n"
            "#" + "x" * 100_000 + "\n"
        )
        self.write("test_matrix.py", source)
        reports = []
        for jobs in ("1", "2"):
            result = self.run_detector("duplicate_tests.py", "test_matrix.py", "--json", "--jobs", jobs)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["units"], 30)
            self.assertEqual(report["tests"], 2)
            reports.append(report)
        self.assertEqual(reports[0], reports[1])

    def test_python_named_literal_table_case_can_match_plain_test(self):
        # A literal table matching real pytest YAML-boundary cases; only one row is duplicated.
        rows = [
            ("description: Reviews: everything.\n", "mapping values are not allowed"),
            ("a scalar\n", "mapping"), ("[one, two]\n", "mapping"), ("42\n", "mapping"),
            ("false\n", "mapping"), ("null\n", "mapping"), ("", "mapping"),
        ]
        template = (
            f"import pytest\nROWS = {rows!r}\n"
            "@pytest.mark.parametrize('header,diagnostic', ROWS)\n"
            "def test_named(header, diagnostic):\n"
            "    result = run(header)\n"
            "    assert result == diagnostic\n"
            "def test_one():\n"
            "    result = run('42\\n')\n"
            "    assert result == 'mapping'\n"
        )
        self.assertEqual(
            self.redundant_pairs("test_named.py", template),
            [["test_named[42\n-mapping]", "test_one"]],
        )
        explained = self.run_detector("duplicate_tests.py", "test_named.py", "--explain", "test_named", "--jobs", "1")
        self.assertEqual(explained.returncode, 0, explained.stderr)
        self.assertIn("test_named[42\n-mapping]", explained.stdout)
        self.assertIn("run('42\\n')", explained.stdout)
        header, _, methods = template.partition("@pytest.mark.parametrize")
        methods = ("@pytest.mark.parametrize" + methods).replace(
            "def test_named(header", "def test_named(self, header"
        ).replace("def test_one():", "def test_one(self):")
        self.assertEqual(
            self.redundant_pairs("test_named.py", header + "class TestRows:\n" + indent(methods, "    ")),
            [["TestRows::test_named[42\n-mapping]", "TestRows::test_one"]],
        )
        # Reassigned or computed values are still symbolic, not resolved from stale literals.
        for change in ("ROWS = build_rows()\n", "ROWS = [('old', 'old')]\nROWS = [('new', 'new')]\n"):
            with self.subTest(change=change):
                source = template.replace(f"ROWS = {rows!r}\n", change)
                self.assertEqual(self.redundant_pairs("test_named.py", source), [])

        # A table with other references may have different rows at collection.
        # Restore no large table whose original static binding is uncertain.
        for other in (
            "ROWS.append(('extra', 'mapping'))", "ROWS += [('extra', 'mapping')]",
            "ROWS[0] = ('other', 'mapping')", "alias = ROWS", "if flag: ROWS = make_rows()",
            "from provider import TABLE as ROWS", "from provider import *",
            "globals()['ROWS'] = make_rows()", "locals()['ROWS'] = make_rows()",
            "vars()['ROWS'] = make_rows()", "exec('ROWS = make_rows()')",
            "eval(" + repr("globals().__setitem__('ROWS', make_rows())") + ")",
            "def ROWS(): pass", "class ROWS: pass", "def helper(ROWS): pass",
            "try: pass\nexcept Exception as ROWS: pass",
            "match value:\n    case ROWS: pass", "match value:\n    case [*ROWS]: pass",
            "match value:\n    case {**ROWS}: pass", "def helper():\n    global ROWS",
            "def outer():\n    ROWS = None\n    def inner():\n        nonlocal ROWS",
        ):
            with self.subTest(other=other):
                source = template.replace(f"ROWS = {rows!r}\n", f"ROWS = {rows!r}\n{other}\n")
                self.assertEqual(self.redundant_pairs("test_named.py", source), [])

    def test_python_indirect_parametrize_keeps_fixture_inputs_distinct(self):
        # pytest sends indirect values to a transforming fixture, not to the body.
        # Large named tables, small named tables and inline rows use the same scanner.
        body = "    result = value.rsplit('/', 1)[-1]\n    assert result.startswith('case-')\n"
        fixture = (
            "import pytest\n@pytest.fixture\ndef value(request):\n"
            "    return 'fixture/' + request.param\n"
            "MODE = True\nOPTIONS = {'indirect': True}\n"
        )
        for size in (1, 16):
            rows = [f"case-{i:03}" for i in range(size)]
            for table in ("ROWS", repr(rows)):
                for option, indirect_cases in (
                    ("", size), (", indirect=False", size), (", indirect=[]", size), (", indirect=()", size), (", indirect=''", size), (", indirect=b''", size),
                    (", False", size), (", indirect=True", size),
                    (", indirect=['value']", size), (", ('value',)", size),
                    (", indirect=MODE", 1), (", indirect=['missing']", 1), (", indirect=[1]", 1), (", indirect=[[]]", 1), (", indirect=None", 1), (", **OPTIONS", 1), (", *(True,)", 1), (", True, *(None, 'class')", 1),
                ):
                    with self.subTest(size=size, table=table, option=option):
                        direct = f"@pytest.mark.parametrize('value', {table})\n"
                        other = f"@pytest.mark.parametrize('value', {table}{option})\n"
                        source = fixture + f"ROWS = {rows!r}\n"
                        source += f"{direct}def test_direct(value):\n{body}"
                        source += f"{other}def test_other(value):\n{body}"
                        self.write("test_indirect.py", source)
                        result = self.run_detector("duplicate_tests.py", "test_indirect.py", "--json", "--jobs", "1")
                        self.assertEqual(result.returncode, 0, result.stderr)
                        report = json.loads(result.stdout)
                        self.assertEqual(report["units"], size + indirect_cases)
                        direct_mode = option in ("", ", indirect=False", ", indirect=[]", ", indirect=()", ", indirect=''", ", indirect=b''", ", False")
                        self.assertEqual(len(report["groups"]), size if direct_mode else 0, result.stdout)
                        if direct_mode:
                            self.assertTrue(all(g["kind"] == "REDUNDANT" for g in report["groups"]))
                # Same fixture route and same row still match. Distinct rows/scope do not.
                for second, expected in ((table, size), (repr(["case-other"]), 0)):
                    source = fixture + f"ROWS = {rows!r}\n"
                    mark = "@pytest.mark.parametrize('value', {}, indirect=True)\n"
                    source += f"{mark.format(table)}def test_a(value):\n{body}"
                    source += f"{mark.format(second)}def test_b(value):\n{body}"
                    self.assertEqual(len(self.redundant_pairs("test_indirect.py", source)), expected)
                source = source.replace(repr(["case-other"]), table).replace(
                    f"{table}, indirect=True)\ndef test_b", f"{table}, indirect=True, scope='class')\ndef test_b"
                )
                self.assertEqual(self.redundant_pairs("test_indirect.py", source), [])
                source = source.replace("scope='class'", "scope=None")
                self.assertEqual(len(self.redundant_pairs("test_indirect.py", source)), size)
                source = source.replace("indirect=True, scope=None", "True, None, 'class'")
                self.assertEqual(self.redundant_pairs("test_indirect.py", source), [])

        # Actual pytest executes both routes: all 32 cases pass, but only the
        # indirect path receives a fixture-prefixed value.
        rows = [f"case-{i:03}" for i in range(16)]
        source = fixture + f"ROWS = {rows!r}\nFIXTURE_ROWS = {rows!r}\n"
        source += f"@pytest.mark.parametrize('value', ROWS)\ndef test_direct(value):\n{body}"
        source += f"@pytest.mark.parametrize(argnames='value', argvalues=FIXTURE_ROWS, indirect=True)\ndef test_other(value):\n{body}"
        self.write("test_indirect.py", source)
        actual = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "test_indirect.py"], cwd=self.root,
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(actual.returncode, 0, actual.stdout + actual.stderr)
        self.assertIn("32 passed", actual.stdout)
        self.assertEqual(self.redundant_pairs("test_indirect.py", source), [])

    def test_python_single_name_sequence_unpacks_like_pytest(self):
        # Actual pytest values and detector substitutions must agree.
        source = (
            "import pytest\n"
            "def run(value):\n    return value\n"
            "@pytest.mark.parametrize(['value'], [('alpha',), ['beta'], pytest.param('gamma'), 'x', b'y'])\n"
            "def test_list(value):\n    result = run(value)\n    assert result in ('alpha', 'beta', 'gamma', 'x', 121)\n"
            "@pytest.mark.parametrize(('value',), [(('nested',),)])\n"
            "def test_tuple(value):\n    result = run(value)\n    assert result == ('nested',)\n"
            "@pytest.mark.parametrize('value', [('scalar',), pytest.param(('wrapped',))])\n"
            "def test_string(value):\n    result = run(value)\n    assert result in (('scalar',), ('wrapped',))\n"
        )
        self.write("test_unpack.py", source)
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "test_unpack.py"], cwd=self.root,
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("8 passed", result.stdout)
        explained = self.run_detector("duplicate_tests.py", "test_unpack.py", "--explain", "test_", "--jobs", "1")
        self.assertEqual(explained.returncode, 0, explained.stderr)
        actual = re.findall(r"  act     (.*run\(.*\))", explained.stdout)
        self.assertEqual([re.sub(r"^.*?run", "run", row) for row in actual],
                         ["run('alpha')", "run('beta')", "run('gamma')", "run('x')", "run(121)", "run(('nested',))",
                          "run(('scalar',))", "run(('wrapped',))"])

    def test_python_indirect_wrapper_local_fixture_scope_survives_cross_file(self):
        self.write("conftest.py", "import pytest\n@pytest.fixture\ndef wrapper(value):\n    return value\n")
        module = (
            "import pytest\n"
            "@pytest.fixture(name='value')\n"
            "def local(request):\n    result = PREFIX + request.param\n    print(result)\n    return result\n"
            "def run(value):\n    return value\n"
            "@pytest.mark.parametrize(['value'], [('a',), ('b',)], indirect=True)\n"
            "def test_wrapper(wrapper):\n    result = run(wrapper)\n    assert result.endswith(('/a', '/b'))\n"
        )
        for filename, prefix in (("test_a.py", "'first/'"), ("test_b.py", "'second/'")):
            self.write(filename, module.replace("PREFIX", prefix))
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-s", "test_a.py", "test_b.py"], cwd=self.root,
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("4 passed", result.stdout)
        # Both identical test bodies really receive distinct fixture values.
        for value in ("first/a", "first/b", "second/a", "second/b"):
            self.assertIn(value, result.stdout)
        report = self.run_detector("duplicate_tests.py", "test_a.py", "test_b.py", "--cross-file", "--json", "--jobs", "1")
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertEqual(json.loads(report.stdout)["groups"], [], report.stdout)
        for filename in ("test_a.py", "test_b.py"):
            explained = self.run_detector("duplicate_tests.py", filename, "--explain", "test_wrapper", "--jobs", "1")
            self.assertIn(f"value@{filename}", explained.stdout)
            self.assertIn("indirect value='a'", explained.stdout)
            self.assertIn("indirect value='b'", explained.stdout)

    def test_python_indirect_class_wrapper_scope(self):
        self.write("conftest.py", "import pytest\n@pytest.fixture\ndef wrapper(value):\n    return value\n")
        module = (
            "import pytest\n"
            "PREFIX = @PREFIX@\n"
            "class Base:\n"
            "    @pytest.fixture\n"
            "    def value(self, request):\n        result = PREFIX + request.param\n        print(result)\n        return result\n"
            "@pytest.mark.parametrize(('value',), [('a',)], indirect=True)\n"
            "class TestWrapper(Base):\n"
            "    def test_wrapper(self, wrapper):\n        result = run(wrapper)\n        assert result.endswith('/a')\n"
            "def run(value):\n    return value\n"
        )
        for filename, prefix in (("test_a.py", "'first/'"), ("test_b.py", "'second/'")):
            self.write(filename, module.replace("@PREFIX@", prefix))
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-s", "test_a.py", "test_b.py"], cwd=self.root,
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("2 passed", result.stdout)
        self.assertIn("first/a", result.stdout)
        self.assertIn("second/a", result.stdout)
        report = self.run_detector("duplicate_tests.py", "test_a.py", "test_b.py", "--cross-file", "--json", "--jobs", "1")
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertEqual(json.loads(report.stdout)["groups"], [], report.stdout)
        for filename in ("test_a.py", "test_b.py"):
            explained = self.run_detector("duplicate_tests.py", filename, "--explain", "test_wrapper", "--jobs", "1")
            self.assertIn(f"value@{filename}::TestWrapper", explained.stdout)

    def test_python_inherited_indirect_marks_route_wrapper_fixture_scope(self):
        fixture = (
            "@pytest.fixture\n"
            "def value(request):\n    result = PREFIX + request.param\n"
            "    print(result)\n    return result\n"
        )
        method = (
            "    def test_wrapper(self, wrapper):\n"
            "        result = run(wrapper)\n"
            "        assert result.endswith('/a') or result == 'a'\n"
        )
        for mark_style, bases, location, option, expected in (
            ("decorator", "Base", "module", "True", 0),
            ("assignment", "Base", "class", "['value']", 0),
            ("list", "Middle", "override", "('value',)", 0),
            ("decorator", "Left, Right", "class", "MODE", 0),
            ("assignment", "Empty, Middle", "module", "True", 0),
            ("decorator", "Base", "shared", "True", 1),
            ("assignment", "Base", "module", "False", 1),
            ("list", "Left, Right", "class", "[]", 1),
        ):
            with self.subTest(style=mark_style, bases=bases, location=location, indirect=option):
                mark = f"pytest.mark.parametrize('value', ['a'], indirect={option})"
                decorator = f"@{mark}\n" if mark_style == "decorator" else ""
                assignment = {
                    "decorator": "",
                    "assignment": f"    pytestmark = {mark}\n",
                    "list": f"    pytestmark = [pytest.mark.usefixtures('wrapper'), {mark}]\n",
                }[mark_style]
                shared = "import pytest\n@pytest.fixture\ndef wrapper(value):\n    return value\n"
                if location == "shared":
                    shared += fixture.replace("PREFIX", "'shared/'")
                self.write("conftest.py", shared)
                module = "import pytest\nMODE = True\nPREFIX = @PREFIX@\ndef run(value):\n    return value\n"
                if location == "module":
                    module += fixture
                module += f"{decorator}class Base:\n{assignment}"
                if location in ("class", "override"):
                    class_fixture = fixture.replace("value(request)", "value(self, request)")
                    if location == "override":
                        class_fixture = class_fixture.replace("PREFIX", "'base/'")
                    module += indent(class_fixture, "    ")
                module += "    pass\nclass Middle(Base):\n    pytestmark = []\n"
                module += "class Left(Base):\n    pass\nclass Right(Base):\n    pass\nclass Empty:\n    pass\n"
                module += f"class TestWrapper({bases}):\n"
                if location == "override":
                    module += indent(fixture.replace("value(request)", "value(self, request)"), "    ")
                module += method
                for filename, prefix in (("test_a.py", "'first/'"), ("test_b.py", "'second/'")):
                    self.write(filename, module.replace("@PREFIX@", prefix))
                actual = subprocess.run(
                    [sys.executable, "-m", "pytest", "-q", "-s", "test_a.py", "test_b.py"],
                    cwd=self.root, capture_output=True, text=True, timeout=30,
                )
                self.assertEqual(actual.returncode, 0, actual.stdout + actual.stderr)
                self.assertIn("2 passed", actual.stdout)
                report = self.run_detector(
                    "duplicate_tests.py", "test_a.py", "test_b.py", "--cross-file", "--json", "--jobs", "1"
                )
                self.assertEqual(report.returncode, 0, report.stderr)
                parsed = json.loads(report.stdout)
                self.assertEqual(parsed["tests"], 2, report.stdout)
                self.assertEqual(len(parsed["groups"]), expected, report.stdout)
                if expected == 0:
                    self.assertIn("first/a", actual.stdout)
                    self.assertIn("second/a", actual.stdout)
                    scope = "::TestWrapper" if location in ("class", "override") else ""
                    for filename in ("test_a.py", "test_b.py"):
                        explained = self.run_detector(
                            "duplicate_tests.py", filename, "--explain", "test_wrapper", "--jobs", "1"
                        )
                        self.assertEqual(explained.returncode, 0, explained.stderr)
                        self.assertIn(f"value@{filename}{scope}", explained.stdout)
                elif location == "shared":
                    self.assertEqual(actual.stdout.count("shared/a"), 2)
                else:
                    self.assertNotIn("first/a", actual.stdout)
                    self.assertNotIn("second/a", actual.stdout)

    def test_python_partial_indirect_rows_preserve_direct_values_and_marks(self):
        source = (
            "import pytest\n"
            "@pytest.mark.parametrize('value, expected', ["
            "pytest.param('a', 'expected-a', id='active'), "
            "pytest.param('b', 'expected-b', id='skipped', marks=pytest.mark.skip)], indirect=['value'])\n"
            "def test_indirect(value, expected):\n"
            "    result = run(value)\n    assert result == expected\n"
            "@pytest.mark.parametrize('value, expected', [('a', 'expected-a')])\n"
            "def test_direct(value, expected):\n"
            "    result = run(value)\n    assert result == expected\n"
        )
        self.write("test_partial.py", source)
        result = self.run_detector("duplicate_tests.py", "test_partial.py", "--json", "--jobs", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["units"], 3)
        self.assertEqual(report["groups"], [])
        self.assertEqual([member["test"] for member in report["inactive_tests"]], ["test_indirect[skipped]"])
        explained = self.run_detector("duplicate_tests.py", "test_partial.py", "--explain", "test_indirect", "--jobs", "1")
        self.assertEqual(explained.returncode, 0, explained.stderr)
        self.assertIn("run(value)", explained.stdout)
        self.assertIn("expected-a", explained.stdout)
        self.assertIn("indirect value='a'", explained.stdout)
        self.assertIn("value@", explained.stdout)
        # Changing which arg is indirect must preserve the other argument's literal value.
        other = source.replace("indirect=['value']", "indirect=['expected']")
        self.write("test_partial.py", other)
        explained = self.run_detector("duplicate_tests.py", "test_partial.py", "--explain", "test_indirect", "--jobs", "1")
        self.assertEqual(explained.returncode, 0, explained.stderr)
        self.assertIn("run('a')", explained.stdout)
        self.assertIn("indirect expected='expected-a'", explained.stdout)
        stacked = (
            "import pytest\n@pytest.mark.parametrize('value', ['a', 'b'], indirect=True)\n"
            "@pytest.mark.parametrize('expected', [1, 2])\n"
            "def test_rows(value, expected):\n"
            "    result = run(value)\n    assert result == expected\n"
        )
        self.write("test_partial.py", stacked)
        explained = self.run_detector("duplicate_tests.py", "test_partial.py", "--explain", "test_rows", "--jobs", "1")
        self.assertEqual(explained.returncode, 0, explained.stderr)
        for label in ("a-1", "a-2", "b-1", "b-2"):
            self.assertIn(f"test_rows[{label}]", explained.stdout)
        self.assertIn("indirect value='a'", explained.stdout)
        self.assertIn("indirect value='b'", explained.stdout)
        self.assertIn("run(value)", explained.stdout)
        # Class decorator and class pytestmark are deliberately symbolic, but
        # routing through a fixture must still distinguish their setup.
        method = "    def test_a(self, value):\n        result = run(value)\n        assert result.ok\n"
        for template in (
            f"import pytest\n@ONE@\nclass TestA:\n{method}@TWO@\nclass TestB:\n{method}",
            f"import pytest\nclass TestA:\n    pytestmark = ONE\n{method}"
            f"class TestB:\n    pytestmark = TWO\n{method}",
        ):
            # Keep template markers in the same form for both class styles.
            template = template.replace("= ONE", "= @ONE@").replace("= TWO", "= @TWO@")
            prefix = "@" if template.startswith("import pytest\n@ONE@") else ""
            direct = prefix + "pytest.mark.parametrize('value', ['a'])"
            indirect = prefix + "pytest.mark.parametrize('value', ['a'], indirect=True)"
            self.assert_data_source_separates("test_class.py", template, direct, indirect)
        # Module marks are read in the same symbolic path. Compare matching marks
        # and ensure different fixture routing prevents a cross-file group.
        for option, expected in (("", 1), (", indirect=True", 0)):
            module = (
                "import pytest\npytestmark = pytest.mark.parametrize('value', ['a']@OPTION@)\n"
                "def test_a(value):\n    result = run(value)\n    assert result.ok\n"
            )
            self.write("test_a.py", module.replace("@OPTION@", ""))
            self.write("test_b.py", module.replace("@OPTION@", option))
            result = self.run_detector("duplicate_tests.py", "test_a.py", "test_b.py",
                                       "--json", "--jobs", "1", "--cross-file")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(len(json.loads(result.stdout)["groups"]), expected, result.stdout)
        # Identical indirect row data still uses separately scoped local fixtures.
        local = (
            "import pytest\n@pytest.fixture\ndef value(request):\n    return @PREFIX@ + request.param\n"
            "@pytest.mark.parametrize('value', ['a'], indirect=True)\n"
            "def test_local(value):\n    result = run(value)\n    assert result.ok\n"
        )
        self.write("test_a.py", local.replace("@PREFIX@", "'first/'"))
        self.write("test_b.py", local.replace("@PREFIX@", "'second/'"))
        result = self.run_detector("duplicate_tests.py", "test_a.py", "test_b.py",
                                   "--json", "--jobs", "1", "--cross-file")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["groups"], [])

    def test_python_decorators_separate_tests(self):
        body = "    result = run('input text')\n    assert result == 5\n"
        functions = f"@ONE@\ndef test_a():\n{body}\n@TWO@\ndef test_b():\n{body}"
        for one, other in (
            ("@mock.patch('app.clock', new=1)", "@mock.patch('app.clock', new=2)"),
            ("@override_settings(DEBUG=True)", "@override_settings(DEBUG=False)"),
            ("@parameterized.expand([1])", "@parameterized.expand([2])"),
            ("@pytest.mark.freeze_time('2026-01-01')", "@pytest.mark.freeze_time('2026-01-02')"),
            ("@mark.freeze_time(at=1)", "@mark.freeze_time(at=2)"),
            ("@respx.mock", ""),
            ("@expectedFailure", ""),
            ("@outer(1)\n@inner(2)", "@inner(2)\n@outer(1)"),
        ):
            self.assert_data_source_separates("test_fn.py", functions, one, other)
        for marker in (
            "@pytest.mark.slow",
            "@mark.slow()",
            "@tag('slow')",
            "@pytest.mark.skipif(OLD, reason='old')",
            "@skipUnlessDBFeature('json')",
            "@pytest.mark.xfail(OLD, reason='old')",
            "@pytest.mark.parametrize('n', [1])",
        ):
            with self.subTest(marker=marker):
                source = functions.replace("@ONE@", marker).replace("@TWO@", "")
                self.assertEqual(len(self.redundant_pairs("test_fn.py", source)), 1, source)
        requested = functions.replace("@ONE@", "@pytest.mark.usefixtures('db')").replace("@TWO@", "")
        requested = requested.replace("test_b()", "test_b(db)")
        self.assertEqual(self.redundant_pairs("test_fn.py", requested), [["test_a", "test_b"]])

    def test_python_class_decorators_and_marks_separate_tests(self):
        method = "    def test_a(self):\n        result = run('input text')\n        assert result == 5\n"
        classes = f"@ONE@\nclass TestA:\n{method}\n@TWO@\nclass TestB:\n{method}"
        self.assert_data_source_separates("test_c.py", classes, "@settings(A=1)", "@settings(A=2)")
        marks = f"class TestA:\n    pytestmark = @ONE@\n{method}\nclass TestB:\n    pytestmark = @TWO@\n{method}"
        for one, other in (
            ("pytest.mark.freeze_time('2026-01-01')", "pytest.mark.freeze_time('2026-01-02')"),
            ("pytest.mark.usefixtures('small')", "[pytest.mark.usefixtures('large')]"),
        ):
            self.assert_data_source_separates("test_m.py", marks, one, other)
        table = method.replace("(self)", "(self, n)")
        source = classes.replace(method, table).replace("@ONE@", "@pytest.mark.parametrize('n', [1], ids=['one'])")
        source = source.replace("@TWO@", "@pytest.mark.parametrize('n', [1])")
        self.assertEqual(self.redundant_pairs("test_c.py", source), [["TestA::test_a", "TestB::test_a"]])
        own = f"class TestA:\n{method}".replace("    def", "    @settings(A=1)\n    def")
        source = f"{own}\n@settings(A=1)\nclass TestB:\n{method}"
        self.assertEqual(self.redundant_pairs("test_c.py", source), [["TestA::test_a", "TestB::test_a"]])

    def test_python_class_setup_separates_tests(self):
        method = "    def test_a(self):\n        result = run('input text')\n        assert result == 5\n"
        members = "class TestA:\n" + f"@ONE@\n{method}\nclass TestB:\n" + f"@TWO@\n{method}"
        for one, other in (
            ("    def setUp(self):\n        save(1)", "    def setUp(self):\n        save(2)"),
            ("    def setup_method(self):\n        save(1)", ""),
            ("    @pytest.fixture\n    def app(self):\n        return 1", "    @pytest.fixture\n    def app(self):\n        return 2"),
            ("    async def asyncSetUp(self):\n        save(1)", "    async def asyncSetUp(self):\n        save(2)"),
            ("    fixtures = ['a.json']", "    fixtures = ['b.json']"),
            ("    class Meta:\n        size = 1", "    class Meta:\n        size = 2"),
            ("    class testdata:\n        size = 1", "    class testdata:\n        size = 2"),
        ):
            self.assert_data_source_separates("test_c.py", members, one, other)
        for ignored in (
            "    'A docstring.'",
            "    pass",
            "    maxDiff = None",
            "    pytestmark = pytest.mark.slow",
        ):
            with self.subTest(ignored=ignored):
                source = members.replace("@ONE@", ignored).replace("@TWO@", "")
                self.assertEqual(self.redundant_pairs("test_c.py", source), [["TestA::test_a", "TestB::test_a"]])
        one, other = "    size = 1\n    def setUp(self):\n        save()", "    def setUp(self):\n        save()\n    size = 1"
        source = members.replace("@ONE@", one).replace("@TWO@", other)
        self.assertEqual(len(self.redundant_pairs("test_c.py", source)), 1, source)
        source = f"class TestA(object):\n{method}\nclass TestB:\n{method}"
        self.assertEqual(len(self.redundant_pairs("test_c.py", source)), 1, source)
        other = method.replace("test_a", "test_b")
        source = f"class TestA:\n    size = 1\n{method}\n{other}"
        self.assertEqual(self.redundant_pairs("test_c.py", source), [["TestA::test_a", "TestA::test_b"]])
        source = f"class TestA:\n{method}\nclass TestB:\n{other}".replace("    def", "    async def")
        self.assertEqual(len(self.redundant_pairs("test_c.py", source)), 1, source)

    def test_python_files_with_every_statement_kind_are_read(self):
        shared = (
            "async def helper(): pass", "class Meta: pass", "size = 1", "size += 1", "size: int = 1", "del size",
            "for n in range(3):\n    if n: break\n    else: continue", "while False: pass", "with run() as f: pass",
            "match run():\n    case [1, *rest]: pass", "try: raise ValueError\nexcept ValueError as e: pass",
            "try: pass\nexcept* ValueError: pass", "assert True", "import os", "from os import path", "global count", "run()",
        )  # fmt: skip
        if sys.version_info >= (3, 12):
            shared += ("type Item = int", "type testItem[T] = list[T]")
        in_test = (
            "async for n in run(): pass", "async with run() as f: pass",
            "size = 1\ndef inner():\n    nonlocal size\n    return size",
        )  # fmt: skip
        members = indent("\n".join(shared), "    ")
        body = indent("\n".join((*shared, *in_test)), "        ")
        test = "    async def test_a(self):\n@BODY@\n        assert run('input text') == 5\n"
        source = (
            f"{chr(10).join(shared)}\nclass Base:\n{members}\n"
            f"class TestA(Base):\n{members}\n{test}\nclass TestB:\n{test}"
        ).replace("@BODY@", body)
        kinds = {type(node) for node in ast.walk(ast.parse(source))}
        # A new Python adds kinds: give each one a line above.
        self.assertEqual({kind.__name__ for kind in ast.stmt.__subclasses__() if kind not in kinds}, set())
        self.write("test_k.py", source)
        for script, *options in (("duplicate_tests.py", "--jobs", "1"), ("weak_negatives.py",)):
            with self.subTest(script=script):
                result = self.run_detector(script, "test_k.py", *options)
                self.assertEqual(result.returncode, 0, result.stderr)
        explained = self.run_detector("duplicate_tests.py", "test_k.py", "--explain", "TestA::test_a", "--jobs", "1")
        self.assertEqual("type testItem[T] = list[T]" in explained.stdout, sys.version_info >= (3, 12), explained.stdout)

    def test_python_base_classes_separate_tests(self):
        method = "    def test_a(self):\n        result = run('input text')\n        assert result == 5\n"
        bases = (
            "class Root:\n    size = 0\nclass Small(Root):\n    size = 1\nclass Large(Root):\n    size = 2\n"
            "class AlsoSmall(Root):\n    size = 1\nclass One:\n    size = 1\nclass OneOverTwo(One):\n    size = 2\n"
            "class Two:\n    size = 2\nclass TwoOverOne(Two):\n    size = 1\n"
            "@settings(A=1)\nclass First:\n    pass\n@settings(A=2)\nclass Second:\n    pass\n"
            "class Few:\n    pytestmark = pytest.mark.usefixtures('few')\nclass Many:\n    pytestmark = pytest.mark.usefixtures('many')\n"
            "class Loop(Loop):\n    pass\n"
        )
        classes = f"{bases}class TestA(@ONE@):\n{method}\nclass TestB(@TWO@):\n{method}"
        for one, other in (
            ("Small", "Large"),
            ("OneOverTwo", "TwoOverOne"),
            ("First", "Second"),
            ("Few", "Many"),
            ("TestCase", "TransactionTestCase"),
            ("Loop", "Small"),
        ):
            self.assert_data_source_separates("test_b.py", classes, one, other)
        source = classes.replace("@ONE@", "Small").replace("@TWO@", "AlsoSmall")
        self.assertEqual(self.redundant_pairs("test_b.py", source), [["TestA::test_a", "TestB::test_a"]])

    def test_python_tests_with_different_class_setup_can_only_share_a_table(self):
        act = "    def @NAME@(self):\n        result = run(self.path, 'input text')\n        assert result.a == 'one'\n"
        more = "        assert result.b == 'two'\n"

        def groups(first, second, one="1", other="2", mark=""):
            self.write(
                "test_t.py",
                f"class TestA:\n    path = {one}\n{first.replace('@NAME@', 'test_a')}\n"
                f"{mark}class TestB:\n    path = {other}\n{second.replace('@NAME@', 'test_b')}",
            )
            result = self.run_detector("duplicate_tests.py", "test_t.py", "--json", "--jobs", "1")
            self.assertEqual(result.returncode, 0, result.stderr)
            return [
                (g["kind"], *re.findall(r"their (.*) differ, so", g["reason"])) for g in json.loads(result.stdout)["groups"]
            ]

        self.assertEqual(groups(act, act, other="1"), [("REDUNDANT",)])
        self.assertEqual(groups(act, act), [("PARAMETRIZE", "class setups")])
        self.assertEqual(groups(act, act, mark="@settings(A=1)\n"), [("PARAMETRIZE", "decorators and class setups")])
        explained = self.run_detector("duplicate_tests.py", "test_t.py", "--explain", "test_b", "--jobs", "1")
        self.assertIn("\n  class   path = 2\n  act ", explained.stdout)
        self.assertEqual(groups(act, act + more, other="1"), [("SUBSUMED",)])
        self.assertEqual(groups(act, act + more), [])
        extra = act.replace("text'", "text', limit=3")
        self.assertEqual(groups(act, extra, other="1"), [("PARAMETRIZE",)])
        self.assertEqual(groups(act, extra), [])

    def test_python_tests_with_different_decorators_can_only_share_a_table(self):
        def kinds(first, second, one="@settings(A=1)", other="@settings(A=2)"):
            self.write("test_t.py", f"{one}\ndef test_a():\n{first}\n{other}\ndef test_b():\n{second}")
            result = self.run_detector("duplicate_tests.py", "test_t.py", "--json", "--jobs", "1")
            self.assertEqual(result.returncode, 0, result.stderr)
            return [(g["kind"], g["match"], "decorators differ" in g["reason"]) for g in json.loads(result.stdout)["groups"]]

        act = "    result = run('input text')\n"
        small, big = act + "    assert result.a == 'one'\n", act + "    assert result.a == 'one'\n    assert result.b == 'two'\n"
        rest = act + "    assert result.b == 'two'\n    assert result.c == 'six'\n    assert result.d == 'ten'\n"
        same = "@settings(A=1)"
        self.assertEqual(kinds(small, small, other=same), [("REDUNDANT", "exact", False)])
        self.assertEqual(kinds(small, small), [("PARAMETRIZE", "shape", True)])
        explained = self.run_detector("duplicate_tests.py", "test_t.py", "--explain", "test_b", "--jobs", "1")
        self.assertIn("test_b  fixtures=[]  decorators=['settings(A=2)']\n", explained.stdout)
        self.assertEqual(kinds(small, big, other=same), [("SUBSUMED", "exact", False)])
        self.assertEqual(kinds(small, big), [])
        self.assertEqual(kinds(small, rest, other=same), [("FOLD", "exact", False)])
        self.assertEqual(kinds(small, rest), [])
        extra = small.replace("text'", "text', limit=3")
        self.assertEqual(kinds(small, extra, other=same), [("PARAMETRIZE", "kwarg-superset", False)])
        self.assertEqual(kinds(small, extra), [])
        other_input = small.replace("input", "other")
        self.assertEqual(kinds(small, other_input, other=same), [("PARAMETRIZE", "shape", False)])
        self.assertEqual(kinds(small, other_input), [("PARAMETRIZE", "shape", True)])
        # Nine unrelated tests make a shared literal count as a signal.
        others = "".join(f"def test_o{i}():\n    x{i} = go{i}('thing {i}')\n    assert x{i}.z{i} == {i}\n" for i in range(9))
        # Tests made only of assertions with no recorded action stay ungrouped, decorated or not.
        checks = "    assert size(10) == 'eleven bytes'\n    assert size(20) == 'twenty bytes'\n"
        self.assertEqual(kinds(checks, checks + others, other=same), [])
        self.assertEqual(kinds(checks, checks + others), [])
        # A FOLD family over the cap of six is not repeated as a table.
        folds = [f"{act}    assert result.a == 'value number {c}'\n" for c in "abcdefg"]
        family = folds[1] + "".join(f"def test_{i}():\n{fold}" for i, fold in enumerate(folds[2:]))
        self.assertEqual(kinds(folds[0], family + others, one="", other=""), [("FOLD", "exact", False)])

    def test_rstest_named_and_listed_cases_separate_tests(self):
        body = "{ let r = run(n); assert!(r.ok); }"
        self.assert_data_source_separates(
            "named.rs",
            f"#[rstest]\n#[case::first(@ONE@)]\nfn a(#[case] n: u32) {body}\n"
            f"#[rstest]\n#[case::second(@TWO@)]\nfn b(#[case] n: u32) {body}\n",
            "1",
            "2",
        )
        listed = f"#[@ONE@]\nfn a(n: u32) {body}\n#[@TWO@]\nfn b(n: u32) {body}\n"
        self.assert_data_source_separates("listed.rs", listed, "rstest(n, case(1))", "rstest(n, case(2))")
        self.assert_data_source_separates("test_case.rs", listed, "test_case(1)", "test_case(2)")

    def test_phpunit_data_sources_separate_tests(self):
        body = "{ $r = run($n); $this->assertTrue($r->ok()); }"
        template = (
            f"<?php class T extends TestCase {{\n    @ONE@\n    public function testA(int $n): void {body}\n"
            f"    @TWO@\n    public function testB(int $n): void {body}\n}}\n"
        )
        shared = "\n    ".join(f"#[TestWith([{n}])]" for n in range(10, 30))
        for one, other in (
            ("#[DataProvider('rows')]", "#[DataProvider('other')]"),
            ("#[DataProvider(methodName: 'rows')]", "#[DataProvider(methodName: 'other')]"),
            (r"#[\PHPUnit\Framework\Attributes\DataProvider('rows')]",
             r"#[\PHPUnit\Framework\Attributes\DataProvider('other')]"),
            ("#[DataProviderExternal(Rows::class, 'rows')]", "#[DataProviderExternal(Rows::class, 'other')]"),
            ("#[DataProviderClosure(static fn () => [[1]])]", "#[DataProviderClosure(static fn () => [[2]])]"),
            ("#[TestWith([1])]", "#[TestWith([2])]"),
            ("#[TestWith([1]), TestWith([3])]", "#[TestWith([1]), TestWith([4])]"),
            (f"#[TestWith([1])]\n    {shared}", f"#[TestWith([2])]\n    {shared}"),
            ("#[TestWithJson('[1]')]", "#[TestWithJson('[2]')]"),
            ("/** @dataProvider rows */", "/** @dataProvider other */"),
            ("/** @dataProvider Rows::rows */", "/** @dataProvider Rows::other */"),
            ("/** @testWith [1] */", "/** @testWith [2] */"),
            ("/**\n     * @testWith [1]\n     *           [3]\n     * @group x\n     */",
             "/**\n     * @testWith [1]\n     *           [4]\n     * @group x\n     */"),
        ):  # fmt: skip
            self.assert_data_source_separates("DataTest.php", template, one, other)
        relaid = template.replace("@ONE@", "/** @testWith [1]\n     *    [2]\n     * @group x\n     */")
        relaid = relaid.replace("@TWO@", "/**\n     * @testWith\n     * [1]\n     * [2] */")
        self.assertEqual(self.redundant_pairs("DataTest.php", relaid), [["testA", "testB"]])

    def test_phpunit_test_markers_belong_to_their_own_method(self):
        rows = "\n    ".join(f"#[TestWith([{n}])]" for n in range(5))
        self.write(
            "MarkerTest.php",
            "<?php class T extends TestCase {\n"
            f"    #[Test]\n    {rows}\n    public function farMarker(int $n): void {{ $this->assertTrue(run($n)); }}\n"
            r"    #[\PHPUnit\Framework\Attributes\Test]" "\n    public function qualifiedMarker(): void { $this->go(); }\n"
            "    private function helperOfMarker(): void {}\n"
            "    #[UsesClass(Test::class)]\n    private function otherMarker(): void {}\n"
            "    /** @test */\n    public function documentedMarker(): void { $this->go(); }\n"
            "    private function lastMarker(): void {}\n}\n",
        )  # fmt: skip
        result = self.run_detector("duplicate_tests.py", "MarkerTest.php", "--explain", "Marker")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            re.findall(r"^MarkerTest\.php:\d+  (\w+)", result.stdout, re.MULTILINE),
            ["farMarker", "qualifiedMarker", "documentedMarker"],
            result.stdout,
        )

    def test_pest_dataset_chains_separate_tests(self):
        body = "function (int $n) { $r = run($n); expect($r->ok())->toBeTrue(); })"
        for chain in ("->with(@)", "->group('x')->with(@)", "->only->with(@)", "->with([9])->with(@)"):
            one, two = chain.replace("@", "@ONE@"), chain.replace("@", "@TWO@")
            self.assert_data_source_separates(
                "PestTest.php", f"<?php uses(T::class);\nit('a', {body}{one};\nit('b', {body}{two};\n", "[1]", "[2]"
            )
        grouped = f"<?php uses(T::class);\nit('a', {body}->group('x')->with([1]);\nit('b', {body}->group('y')->with([1]);\n"
        self.assertEqual(self.redundant_pairs("GroupTest.php", grouped), [["a", "b"]])
        self.assert_data_source_separates(
            "SuiteTest.php",
            f"<?php uses(T::class);\ndescribe('x', function () {{ it('a', {body}; }})->with(@ONE@);\n"
            f"describe('y', function () {{ it('b', {body}; }})->with(@TWO@);\n",
            "[1]",
            "[2]",
        )

    def test_javascript_suite_tables_separate_tests(self):
        def suites(call):
            nested = "{ it('t', () => { const r = run(n); expect(r.ok).toBe(true); }); }"
            return "".join(f"{call.replace('@', x)}('{x}', (n) => {nested});\n" for x in ("@ONE@", "@TWO@"))

        for call in ("describe.each(@)", "describe.for(@)", "describe.only.each(@)"):
            self.assert_data_source_separates("suite.test.js", suites(call), "[1]", "[2]")
        self.assert_data_source_separates("suite.test.js", suites("describe.each`n\n${@}`"), "1", "2")
        case = "('t', (n) => { const r = run(n); expect(r.ok).toBe(true); });\n"
        for call in ("it.each", "it.for", "test.for", "test.concurrent.for"):
            self.assert_data_source_separates("case.test.js", f"{call}(@ONE@){case}{call}(@TWO@){case}", "[1]", "[2]")
        # The same rows reach the callback differently: `.each` spreads [1, 2], `.for` passes the array.
        self.assertEqual(self.redundant_pairs("case.test.js", f"it.each([[1, 2]]){case}it.for([[1, 2]]){case}"), [])
        table = "describe.each([1])('s', (n) => { it.each([5])('t', (m) => { expect(run(n, m)).toBe(1); }); });"
        nested = f"{table}\ndescribe('plain', () => {{ {table} }});\n"
        self.assertEqual(self.redundant_pairs("nested.test.js", nested), [["t", "t"]])

    def test_unfinished_data_sources_do_not_stop_the_scan(self):
        php_test = "test('a', function () { expect(run(1))->toBe(2); })"
        for name, source in (
            ("open.php", "] function testA() { $this->assertTrue(run(1)); }"),
            ("chain.php", f"<?php ; {php_test}->"),
            ("with.php", f"<?php ; {php_test}->with"),
            ("describe.php", f"<?php ; {php_test}; describe"),
            ("suite.js", "test('a', () => { expect(run(1)).toBe(2); });\ndescribe.each([1])"),
            ("modifier.js", "test('a', () => { expect(run(1)).toBe(2); });\ndescribe."),
        ):
            with self.subTest(source=source):
                self.write(name, source)
                result = self.run_detector("duplicate_tests.py", name, "--json", "--jobs", "1")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["tests"], 1)

    def test_tables_do_not_pair_stateful_tests_across_files(self):
        source = (
            "let state;\nbeforeEach(() => { state = make(); });\n"
            "describe.each([1])('s', (n) => { it('t', () => { state.run(n); expect(state.ok).toBe(true); }); });\n"
        )
        self.write("a.test.js", source)
        self.write("b.test.js", source)
        result = self.run_detector("duplicate_tests.py", "*.test.js", "--json", "--jobs", "1", "--cross-file")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual((report["tests"], report["groups"]), (2, []))

    def test_duplicate_detector_keeps_execution_states_separate(self):
        py_body = "    result = run('fixture payload')\n    assert result == 'expected'\n"
        self.write(
            "test.py",
            "import pytest\nimport unittest\n"
            f"@pytest.mark.skip\ndef test_skipped():\n{py_body}"
            f"@unittest.expectedFailure\ndef test_expected_failure():\n{py_body}"
            f"@pytest.mark.xfail(run=False)\ndef test_never_runs():\n{py_body}"
            f"@pytest.mark.skipif(False, reason='active')\ndef test_active():\n{py_body}"
            f"def test_copy():\n{py_body}"
            "class TestSkipped:\n"
            "    pytestmark = [pytest.mark.skip]\n"
            "    def test_inherited(self):\n"
            f"{''.join('    ' + line for line in py_body.splitlines(keepends=True))}"
            "@pytest.mark.parametrize('value', ["
            "pytest.param(10, id='skip', marks=pytest.mark.skip), "
            "pytest.param(20, id='xfail', marks=pytest.mark.xfail)])\n"
            f"def test_parametrized(value):\n{py_body}",
        )
        rs_body = '{ let result = run("fixture payload"); assert_eq!(result, "expected"); }'
        self.write(
            "test.rs",
            f'#[ignore = "inactive"]\n#[test]\nfn skipped() {rs_body}\n'
            f"#[test]\nfn active() {rs_body}\n"
            f"#[test]\nfn copy() {rs_body}\n",
        )
        js_body = '{ const result = run("fixture payload"); expect(result).toBe("expected"); }'
        self.write(
            "test.js",
            f'test.fails("vitest failure", () => {js_body});\n'
            f'test.failing("jest failure", () => {js_body});\n'
            f'test("active", () => {js_body});\n'
            f'test("copy", () => {js_body});\n',
        )
        result = self.run_detector("duplicate_tests.py", "test.*", "--json", "--jobs", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(
            {member["test"]: member["reason"] for member in report["inactive_tests"]},
            {
                "test_skipped": "skip",
                "test_never_runs": "xfail with run=False",
                "TestSkipped::test_inherited": "skip",
                "test_parametrized[skip]": "skip",
                "skipped": "ignore",
            },
        )
        self.assertEqual(
            {member["test"]: member["reason"] for member in report["expected_failure_tests"]},
            {
                "test_expected_failure": "expectedFailure",
                "test_parametrized[xfail]": "xfail",
                "vitest failure": "fails",
                "jest failure": "failing",
            },
        )
        self.assertEqual(
            [(group["kind"], [member["test"] for member in group["members"]]) for group in report["groups"]],
            [("REDUNDANT", ["active", "copy"]), ("REDUNDANT", ["test_active", "test_copy"]),
             ("REDUNDANT", ["active", "copy"])],
        )

    def write_junit(self, *classnames):
        cases = "".join(f'<testcase classname="{c}" name="test_ok"/>' for c in classnames)
        return self.write("r.xml", f'<testsuite name="pytest">{cases}</testsuite>')

    def test_census_does_not_count_a_prefix_of_a_collected_file_as_collected(self):
        (self.root / "tests").mkdir()
        for name in ("test_user.py", "test_user_admin.py", "UserTest.php", "AdminUserTest.php"):
            self.write(f"tests/{name}", "")
        self.write_junit("tests.test_user_admin", "Tests\\AdminUserTest")
        result = self.run_detector("junit_census.py", "r.xml", "--test-files", "tests/*")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("(2 of 4)", result.stdout)
        unseen = result.stdout.split("never mentioned by any report", 1)[1]
        self.assertIn("tests/test_user.py", unseen)
        self.assertIn("tests/UserTest.php", unseen)
        self.assertNotIn("tests/test_user_admin.py", unseen)
        self.assertNotIn("tests/AdminUserTest.php", unseen)

    def test_census_matches_collected_files_through_path_and_class_mentions(self):
        (self.root / "tests").mkdir()
        self.write("tests/test_user.py", "")
        self.write("tests/UserTest.php", "")
        self.write_junit("tests.test_user.TestUser", "Tests\\Unit\\UserTest")
        result = self.run_detector("junit_census.py", "r.xml", "--test-files", "tests/*")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("(0 of 2)", result.stdout)

    def test_census_resolves_exact_file_identity_before_basename_fallback(self):
        for layer in ("unit", "integration"):
            (self.root / "tests" / layer).mkdir(parents=True)
            for leaf in ("test_file.py", "test_module.py"):
                self.write(f"tests/{layer}/{leaf}", "")
        self.write(
            "r.xml",
            '<testsuite name="pytest">'
            '<testcase file="tests/unit/test_file.py" classname="test_file" name="test_ok"/>'
            '<testcase classname="tests.unit.test_module.TestModule" name="test_ok"/>'
            '</testsuite>',
        )
        result = self.run_detector("junit_census.py", "r.xml", "--test-files", "tests/**/*.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        unseen = result.stdout.split("never mentioned by any report (2 of 4)", 1)[1]
        self.assertEqual(
            [line.strip() for line in unseen.splitlines() if line.startswith("  tests/")],
            ["tests/integration/test_file.py", "tests/integration/test_module.py"],
        )

    def test_census_does_not_fall_back_after_explicit_path_mismatch(self):
        (self.root / "tests").mkdir()
        self.write("tests/test_widget.py", "")
        self.write("tests/test_plugin.py", "")
        self.write("test_root.py", "")
        self.write(
            "r.xml",
            '<testsuite name="pytest">'
            '<testcase file="/vendor/test_widget.py" classname="test_widget" name="test_ok"/>'
            '<testcase file="other/test_plugin.py" classname="tests.test_plugin" name="test_ok"/>'
            '<testcase file="test_root.py" classname="tests.test_widget" name="test_ok"/>'
            '</testsuite>',
        )
        result = self.run_detector("junit_census.py", "r.xml", "--test-files", "**/*.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        unseen = result.stdout.split("never mentioned by any report (2 of 3)", 1)[1]
        self.assertEqual(
            [line.strip() for line in unseen.splitlines() if line.startswith("  ")],
            ["tests/test_plugin.py", "tests/test_widget.py"],
        )

    def test_census_matches_rootdir_relative_report_path_on_segment_boundary(self):
        for directory in ("backend/tests", "backend/other", "backend/contests"):
            (self.root / directory).mkdir(parents=True)
        for name in ("backend/tests/test_a.py", "backend/other/test_a.py", "backend/contests/test_a.py"):
            self.write(name, "")
        self.write(
            "r.xml",
            '<testsuite name="pytest">'
            '<testcase file="tests/test_a.py" classname="tests.test_a" name="test_ok"/>'
            '</testsuite>',
        )
        result = self.run_detector("junit_census.py", "r.xml", "--test-files", "backend/**/*.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        unseen = result.stdout.split("never mentioned by any report (2 of 3)", 1)[1]
        self.assertEqual(
            [line.strip() for line in unseen.splitlines() if line.startswith("  backend/")],
            ["backend/contests/test_a.py", "backend/other/test_a.py"],
        )
        self.assertNotIn("collection ambiguous", result.stdout)

    def test_census_reports_rootdir_relative_path_matching_several_files_as_ambiguous(self):
        for directory in ("backend/tests", "frontend/tests", "misc"):
            (self.root / directory).mkdir(parents=True)
        for name in ("backend/tests/test_a.py", "frontend/tests/test_a.py", "misc/test_a.py"):
            self.write(name, "")
        self.write(
            "r.xml",
            '<testsuite name="pytest">'
            '<testcase file="tests/test_a.py" classname="tests.test_a" name="test_ok"/>'
            '</testsuite>',
        )
        result = self.run_detector("junit_census.py", "r.xml", "--test-files", "**/*.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        unseen, ambiguous = result.stdout.split("never mentioned by any report (1 of 3)", 1)[1].split(
            "collection ambiguous from short names", 1
        )
        self.assertIn("misc/test_a.py", unseen)
        self.assertIn("backend/tests/test_a.py", ambiguous)
        self.assertIn("frontend/tests/test_a.py", ambiguous)
        self.assertNotIn("misc/test_a.py", ambiguous)

    def test_census_prefers_exact_report_path_and_matches_deeper_trailing_segments(self):
        for directory in ("tests", "backend/tests", "svc/api/tests", "svc/web"):
            (self.root / directory).mkdir(parents=True)
        for name in ("tests/test_a.py", "backend/tests/test_a.py", "svc/api/tests/test_b.py", "svc/web/test_b.py"):
            self.write(name, "")
        self.write(
            "r.xml",
            '<testsuite name="pytest">'
            '<testcase file="tests/test_a.py" classname="tests.test_a" name="test_ok"/>'
            '<testcase file="tests/test_b.py" classname="tests.test_b" name="test_ok"/>'
            '</testsuite>',
        )
        result = self.run_detector("junit_census.py", "r.xml", "--test-files", "**/*.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        unseen = result.stdout.split("never mentioned by any report (2 of 4)", 1)[1]
        self.assertEqual(
            [line.strip() for line in unseen.splitlines() if line.startswith("  ")],
            ["backend/tests/test_a.py", "svc/web/test_b.py"],
        )
        self.assertNotIn("collection ambiguous", result.stdout)

    def test_census_matches_backslash_and_double_colon_report_paths(self):
        for directory in ("backend/tests", "backend/other"):
            (self.root / directory).mkdir(parents=True)
        for name in ("backend/tests/test_a.py", "backend/other/test_a.py"):
            self.write(name, "")
        for spelling in ("tests\\test_a.py", "tests::test_a.py"):
            with self.subTest(spelling=spelling):
                self.write(
                    "r.xml",
                    '<testsuite name="pytest">'
                    f'<testcase file="{spelling}" classname="tests.test_a" name="test_ok"/>'
                    '</testsuite>',
                )
                result = self.run_detector("junit_census.py", "r.xml", "--test-files", "backend/**/*.py")
                self.assertEqual(result.returncode, 0, result.stderr)
                unseen = result.stdout.split("never mentioned by any report (1 of 2)", 1)[1]
                self.assertEqual(
                    [line.strip() for line in unseen.splitlines() if line.startswith("  backend/")],
                    ["backend/other/test_a.py"],
                )
                self.assertNotIn("collection ambiguous", result.stdout)

    def test_census_matches_backslash_and_double_colon_classnames(self):
        for directory in ("backend/tests", "backend/other"):
            (self.root / directory).mkdir(parents=True)
        for name in ("backend/tests/test_a.py", "backend/other/test_a.py"):
            self.write(name, "")
        for spelling in ("backend\\other\\test_a", "backend::other::test_a"):
            with self.subTest(spelling=spelling):
                self.write(
                    "r.xml",
                    '<testsuite name="pytest">'
                    f'<testcase classname="{spelling}" name="test_ok"/>'
                    '</testsuite>',
                )
                result = self.run_detector("junit_census.py", "r.xml", "--test-files", "backend/**/*.py")
                self.assertEqual(result.returncode, 0, result.stderr)
                unseen = result.stdout.split("never mentioned by any report (1 of 2)", 1)[1]
                self.assertEqual(
                    [line.strip() for line in unseen.splitlines() if line.startswith("  backend/")],
                    ["backend/tests/test_a.py"],
                )
                self.assertNotIn("collection ambiguous", result.stdout)

    def test_rust_should_panic_above_an_indented_test_is_a_candidate(self):
        self.write(
            "test.rs",
            "#[should_panic]\n#[test]\nfn top_level() { run(); }\n"
            "mod tests {\n"
            "    #[should_panic]\n    #[test]\n    fn indented() { run(); }\n"
            "    /// doc\n    #[should_panic]\n    /// more\n\t#[test]\n    fn doc_between() { run(); }\n"
            "    #[should_panic] #[test]\n    fn same_line() { run(); }\n"
            "    #[should_panic(expected = \"bad\")]\n    #[test]\n    fn expected() { run(); }\n"
            "    #[should_panic]\n    const X: u8 = 0;\n    #[test]\n    fn not_attached() { run(); }\n"
            "}\n",
        )
        result = self.run_detector("weak_negatives.py", "test.rs")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            [line.split("  [")[0] + " " + line.split("]  ")[1].split(" ")[0] for line in result.stdout.splitlines()],
            ["test.rs:2 top_level", "test.rs:6 indented", "test.rs:11 doc_between", "test.rs:13 same_line"],
        )

    def test_rust_scans_past_comments_with_three_or_more_slashes(self):
        self.write(
            "doc_comments.rs",
            "/// Avoid #[should_panic] here.\n"
            "#[test]\n"
            "fn col0_doc_only() { run(); }\n"
            "#[should_panic]\n"
            "/// doc\n"
            "#[test]\n"
            "fn col0_real_above_doc() { run(); }\n"
            "mod tests {\n"
            "    /// Avoid #[should_panic] here.\n"
            "    #[test]\n"
            "    fn indented_doc_only() { run(); }\n"
            "    #[should_panic]\n"
            "    /// Avoid #[should_panic] here.\n"
            "    #[test]\n"
            "    fn indented_real_above_literal_doc() { run(); }\n"
            "    #[should_panic]\n"
            '    /// expected = "boom"\n'
            "    #[test]\n"
            "    fn indented_real_above_expected_doc() { run(); }\n"
            '    #[should_panic(expected = "boom")]\n'
            "    /// doc\n"
            "    #[test]\n"
            "    fn expected_attr_above_doc() { run(); }\n"
            '    #[should_panic(expected = "boom")]\n'
            "    /// Avoid #[should_panic] here.\n"
            "    #[test]\n"
            "    fn expected_attr_above_literal_doc() { run(); }\n"
            "    // Avoid #[should_panic] here.\n"
            "    #[test]\n"
            "    fn plain_comment_literal() { run(); }\n"
            "    #[should_panic]\n"
            "    // c\n"
            "    #[test]\n"
            "    fn real_above_plain_comment() { run(); }\n"
            "    //! Avoid #[should_panic] here.\n"
            "    #[test]\n"
            "    fn inner_doc_literal() { run(); }\n"
            "    #[should_panic]\n"
            "    //! inner\n"
            "    #[test]\n"
            "    fn real_above_inner_doc() { run(); }\n"
            "    //// Avoid #[should_panic] here.\n"
            "    #[test]\n"
            "    fn four_slash_literal() { run(); }\n"
            "    #[should_panic]\n"
            "    //// c\n"
            "    #[test]\n"
            "    fn real_above_four_slash() { run(); }\n"
            "    ///// Avoid #[should_panic] here.\n"
            "    #[test]\n"
            "    fn five_slash_literal() { run(); }\n"
            "    #[should_panic]\n"
            "    ///// c\n"
            "    #[test]\n"
            "    fn real_above_five_slash() { run(); }\n"
            "}\n",
        )
        result = self.run_detector("weak_negatives.py", "doc_comments.rs")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            [line.split("  [")[0] + " " + line.split("]  ")[1].split(" ")[0] for line in result.stdout.splitlines()],
            [
                "doc_comments.rs:6 col0_real_above_doc",
                "doc_comments.rs:14 indented_real_above_literal_doc",
                "doc_comments.rs:18 indented_real_above_expected_doc",
                "doc_comments.rs:47 real_above_four_slash",
                "doc_comments.rs:54 real_above_five_slash",
            ],
        )

    def test_weak_negative_line_numbers_and_rust_attributes_match_a_rescan_per_test(self):
        import importlib.util
        import random

        spec = importlib.util.spec_from_file_location("weak_negatives", SCRIPTS / "weak_negatives.py")
        detector = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(detector)

        def leading(text, offset):
            # Attribute lines above the test as str.splitlines() splits the text
            # before it, skipping lines with three or more leading slashes and
            # an unterminated indentation-only part of the test's own line.
            # `//` and `//!` lines stop the walk.
            prior = text[:offset].splitlines(keepends=True)
            if prior and prior[-1] == prior[-1].splitlines()[0] and not prior[-1].strip():
                prior.pop()
            out = []
            for line in reversed(prior):
                stripped = line.strip()
                if stripped.startswith("///"):
                    continue
                if not stripped.startswith("#["):
                    break
                out.append(line)
            return out

        def reference(language, text):
            pattern = {"rs": detector.RS_START, "js": detector.JS_START, "php": detector.PHP_START}[language]
            rows = []
            matches = list(pattern.finditer(text))
            for i, m in enumerate(matches):
                line = text.count("\n", 0, m.start()) + 1
                if language == "rs":
                    panics = "#[should_panic]" in m.group("attrs") or any(
                        "#[should_panic]" in p for p in leading(text, m.start())
                    )
                    rows.append((line, m.group("name"), panics))
                elif language == "php":
                    end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
                    if "->assertStatus(404)" in text[m.start():end]:
                        rows.append(line)
                else:
                    rows.append(line)
            return rows

        rng = random.Random(11)
        breaks = ("\n", "\n", "\n", "\r\n", "\r", "\x0c", "\u2028", "")
        rs_parts = (
            "#[test]",
            "#[should_panic]",
            '#[should_panic(expected = "boom")]',
            "#[ignore]",
            "/// d",
            "/// Avoid #[should_panic] here.",
            '/// expected = "boom"',
            "// c",
            "// Avoid #[should_panic] here.",
            "//! inner",
            "//! Avoid #[should_panic] here.",
            "//// c",
            "//// Avoid #[should_panic] here.",
            "fn x",
            "let a = 1;",
            "  ",
            "\t",
            "",
        )
        js_parts = ('test("a", () => {});', 'it("b", () => {', "});", "x = 1;", "  ", "")
        php_parts = ("function testA() {", "/** @test */ function b() {", "}", "#[Test]", "it('c', fn() =>", "  ", "")
        for _ in range(400):
            for language, parts in (("rs", rs_parts), ("js", js_parts), ("php", php_parts)):
                text = "".join(
                    rng.choice(parts) + rng.choice(("", " ", "    ")) + rng.choice(breaks)
                    for _ in range(rng.randint(1, 25))
                )
                if language == "rs":
                    text = re.sub(r"#\[test\]", lambda m: m.group(0) + f" fn t{rng.randint(0, 99)}() {{}}", text)
                    got = [
                        (line, name, kind == "should-panic")
                        for _, line, kind, name, _ in detector.scan_rust("t.rs", text)
                        if kind == "should-panic"
                    ]
                    want = [row for row in reference("rs", text) if row[2]]
                elif language == "js":
                    got = [line for line, _, _ in detector._blocks(text, detector.JS_START)]
                    want = reference("js", text)
                else:
                    text += "".join(f"function test{n}() {{ $this->assertStatus(404); }}\n" for n in range(2))
                    got = [line for _, line, _, _, _ in detector.scan_php("t.php", text)]
                    want = reference("php", text)
                self.assertEqual(got, want, repr(text))

    def test_census_trailing_path_lookup_matches_a_scan_of_every_key(self):
        import importlib.util
        import random

        spec = importlib.util.spec_from_file_location("junit_census", SCRIPTS / "junit_census.py")
        census = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(census)
        rng = random.Random(7)
        segments = ("tests", "backend", "contests", "unit", "a", "test_a.py", "test_b.py")
        for _ in range(300):
            files = sorted({
                "/".join(rng.choice(segments) for _ in range(rng.randint(1, 5))) + "/test_x.py"
                for _ in range(rng.randint(1, 6))
            })
            keys = {}
            for name in files:
                for spelling in (name, os.path.abspath(name)):
                    keys.setdefault(census.path_key(spelling), set()).add(name)
            probe = rng.choice(files).split("/")
            explicit = "/".join(probe[rng.randint(0, len(probe) - 2):])
            expected = keys.get(explicit) or {
                name for key, names in keys.items() if key.endswith("/" + explicit) for name in names
            }
            confirmed, ambiguous = census.collection_evidence(files, {(explicit, ())})
            self.assertEqual(
                (confirmed, ambiguous),
                (expected, set()) if len(expected) == 1 else (set(), expected),
                (files, explicit),
            )

    def test_duplicate_walk_visits_the_nodes_a_type_checked_walk_visits(self):
        import ast
        import importlib.util

        spec = importlib.util.spec_from_file_location("duplicate_tests", SCRIPTS / "duplicate_tests.py")
        detector = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = detector  # its dataclasses look their module up by name
        self.addCleanup(sys.modules.pop, spec.name, None)
        spec.loader.exec_module(detector)

        def reference(root):
            stack = [root]
            while stack:
                node = stack.pop()
                yield node
                for name in reversed(node._fields):
                    value = getattr(node, name, None)
                    if isinstance(value, list):
                        stack.extend(v for v in reversed(value) if isinstance(v, ast.AST))
                    elif isinstance(value, ast.AST) and not isinstance(value, ast.expr_context):
                        stack.append(value)

        # Identifier, string, int, and constant fields; None in Dict.keys and kw_defaults; ctx.
        source = (
            "from .pkg import name as alias\n"
            "global counter\n"
            "def f(a, /, b=1, *, c, d=2, **kw) -> int:\n"
            "    x = {**base, 'k': [v for v in it if v]}\n"
            "    assert a < b <= c, f'{x!r:>{width}}'\n"
            "    match x:\n"
            "        case Point(1, y=2) | {'k': [*rest]} as m if m:\n"
            "            pass\n"
            "    try:\n"
            "        pass\n"
            "    except* ValueError as e:\n"
            "        raise e from None\n"
        )
        tree = ast.parse(source)
        copy = detector.clone(tree)
        for root in (tree, copy):
            self.assertEqual([id(n) for n in detector.walk(root)], [id(n) for n in reference(root)])
        self.assertFalse({id(n) for n in detector.walk(tree)} & {id(n) for n in detector.walk(copy)})

        # A docstring that is not a signature naming exactly `_fields`: every value is type-checked.
        class Opaque(ast.expr):
            """Not an ASDL signature."""

            _fields = ("label", "child")

        class Untyped(ast.expr):
            """Untyped(label, expr child)"""

            _fields = ("label", "child")

        class Renamed(ast.expr):
            """Renamed(identifier name, expr child)"""

            _fields = ("label", "child")

        for cls, label in ((Opaque, "text"), (Untyped, "text"), (Renamed, ast.Name(id="y", ctx=ast.Load()))):
            node = cls()
            node.label = label
            node.child = ast.Name(id="z", ctx=ast.Load())
            names = [n.id for n in detector.walk(node) if isinstance(n, ast.Name)]
            self.assertIsNone(detector.walk_fields(cls), cls.__name__)
            self.assertEqual(names, ["z"] if label == "text" else ["y", "z"], cls.__name__)

    def test_census_reports_ambiguous_short_names_without_crediting_either_path(self):
        self.write("test_unique.py", "")
        for layer in ("unit", "integration"):
            (self.root / layer).mkdir()
            self.write(f"{layer}/test_same.py", "")
        self.write_junit("test_same", "test_unique")
        result = self.run_detector("junit_census.py", "r.xml", "--test-files", "**/*.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("never mentioned by any report (0 of 3)", result.stdout)
        ambiguous = result.stdout.split("collection ambiguous from short names", 1)[1]
        self.assertIn("integration/test_same.py", ambiguous)
        self.assertIn("unit/test_same.py", ambiguous)
        self.assertNotIn("test_unique.py", ambiguous)

    def test_census_unmatched_glob_and_unreadable_report_are_incomplete_input(self):
        self.write("test_a.py", "")
        self.write_junit("test_a")
        result = self.run_detector("junit_census.py", "r.xml", "--test-files", "test_*.py", "--test-files", "nope/*")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("unmatched pattern (no eligible files): nope/*", result.stderr)
        self.assertIn("(0 of 1)", result.stdout)
        self.write("bad.xml", "<testsuite")
        result = self.run_detector("junit_census.py", "bad.xml")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("cannot read bad.xml", result.stderr)

    def test_census_rejects_non_junit_xml_without_a_partial_census(self):
        self.write_junit("test_a")
        for xml in ("<coverage />", "<coverage><testsuite><testcase /></testsuite></coverage>"):
            with self.subTest(xml=xml):
                self.write("coverage.xml", xml)
                result = self.run_detector("junit_census.py", "r.xml", "coverage.xml")
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertEqual(
                    result.stderr.strip(),
                    "junit_census: coverage.xml: expected a JUnit testsuite or testsuites root, "
                    "got 'coverage'; audit input is incomplete",
                )

    def test_census_accepts_empty_junit_suites(self):
        for tag in ("testsuite", "testsuites"):
            with self.subTest(tag=tag):
                self.write("empty.xml", f"<{tag} />")
                result = self.run_detector("junit_census.py", "empty.xml")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("testcases 0  skipped 0  failed/errored 0", result.stdout)

    def test_guard_pins_unmatched_glob_is_incomplete_input(self):
        self.write("app.py", 'raise ValueError("amount must be a positive integer")\n')
        self.write("test_app.py", 'assert "amount must be a positive integer" in str(error)\n')
        result = self.run_detector("guard_pins.py", "--src", "app.py", "--tests", "test_app.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("1 distinct guard literals in 1 source files; 0 contain", result.stdout)
        for args in (("--src", "nope/**/*.py"), ("--src", "app.py", "--tests", "nope/*.py")):
            with self.subTest(args=args):
                result = self.run_detector("guard_pins.py", *args)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("unmatched pattern (no eligible files): nope/", result.stderr)

    def test_guard_pins_matches_template_fragments_inside_rendered_test_messages(self):
        self.write(
            "app.py",
            'raise ValueError(f"amount {value} must be a positive integer")\n'
            'raise ValueError("unknown currency code %s in the request" % code)\n'
            'raise ValueError(f"{field_name} is required {hint_text}")\n'
            'raise ValueError(f"price {price} exceeds the configured ceiling")\n'
            'raise ValueError("currency must be an ISO 4217 code")\n',
        )
        self.write("app.php", 'throw new RuntimeException("User $id was not found in the directory");\n')
        self.write(
            "app.js",
            "throw new Error(`token has expired and cannot be used: ${name}`);\n"
            "throw new Error(`Refusing to write ${target}: path is outside the output root`);\n",
        )
        self.write(
            "test_app.py",
            'assert "amount -3 must be a positive integer" in str(error)\n'
            'assert "unknown currency code XYZ in the request" in str(error)\n'
            'assert "email is required for signup" in str(error)\n'
            'with pytest.raises(ValueError, match="must be an ISO 4217"):\n',
        )
        self.write("test_app.php", "$this->expectExceptionMessage('User 42 was not found in the directory');\n")
        self.write(
            "test_app.js",
            'expect(() => use()).toThrow("token has expired and cannot be used: abc");\n'
            'expect(() => link()).toThrow("Refusing to write through symlink");\n',
        )
        result = self.run_detector("guard_pins.py", "--src", "app.*", "--tests", "test_app.*")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("8 distinct guard literals in 3 source files; 3 contain", result.stdout)
        rows = result.stdout.split("== first 60 unpinned\n", 1)[1].splitlines()
        self.assertEqual(
            rows,
            [
                "app.js:2  Refusing to write ${target}: path is outside the output root",
                "app.py:3  {field_name} is required {hint_text}",
                "app.py:4  price {price} exceeds the configured ceiling",
            ],
        )

    def test_guard_pins_reads_backtick_strings_in_every_javascript_extension(self):
        for extension in ("js", "jsx", "ts", "tsx", "mjs", "cjs", "mts", "cts"):
            with self.subTest(extension=extension):
                self.write(f"app.{extension}", "throw new Error(`token has expired: ${name}`);\n")
                self.write(f"test.{extension}", "expect(run).toThrow(`token has expired: abc`);\n")
                pinned = self.run_detector("guard_pins.py", "--src", f"app.{extension}", "--tests", f"test.{extension}")
                self.assertIn("1 distinct guard literals in 1 source files; 0 contain", pinned.stdout)
                alone = self.run_detector("guard_pins.py", "--src", f"app.{extension}")
                self.assertIn("1 distinct guard literals in 1 source files; 1 contain", alone.stdout)

    def test_guard_pins_requires_template_fragments_in_order_without_overlap(self):
        self.write(
            "app.py",
            'raise ValueError(f"first part here {x} second part here")\n'
            'raise ValueError(f"alpha bravo charlie {x} delta echo foxtrot")\n'
            'raise ValueError(f"quota exceeded now {a} quota exceeded now")\n'
            'raise ValueError(f"index out of range {i}range for the buffer")\n',
        )
        self.write(
            "test_app.py",
            'assert "second part here and first part here" in str(error)\n'
            'assert "alpha bravo charlie 7 then delta echo foxtrot" in str(error)\n'
            'assert "quota exceeded now for the account" in str(error)\n'
            'assert "index out of range for the buffer" in str(error)\n',
        )
        result = self.run_detector("guard_pins.py", "--src", "app.py", "--tests", "test_app.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("4 distinct guard literals in 1 source files; 3 contain", result.stdout)
        rows = result.stdout.split("== first 60 unpinned\n", 1)[1].splitlines()
        self.assertEqual(
            rows,
            [
                "app.py:1  first part here {x} second part here",
                "app.py:3  quota exceeded now {a} quota exceeded now",
                "app.py:4  index out of range {i}range for the buffer",
            ],
        )

    def test_reporters_reject_negative_limits_before_reading_input(self):
        self.write("app.py", 'raise ValueError("amount must be a positive integer")\n')
        self.write_junit("test_a")
        for script, inputs in (
            ("guard_pins.py", (("--src", "app.py"), ("--src", "missing.py"))),
            ("junit_census.py", (("r.xml",), ("missing.xml",))),
        ):
            for args in inputs:
                for value in ("-1", "-3", "-999"):
                    for option in (("--limit", value), (f"--limit={value}",)):
                        with self.subTest(script=script, args=args, option=option):
                            result = self.run_detector(script, *args, *option)
                            self.assertEqual(result.returncode, 2, result.stderr)
                            self.assertIn("--limit must be non-negative", result.stderr)
                            self.assertEqual(result.stdout, "")
                            self.assertNotIn("unmatched pattern", result.stderr)
                            self.assertNotIn("cannot read", result.stderr)

    def test_guard_limit_preserves_totals_and_bounds_detail_rows(self):
        messages = [f"guard {i:02d} requires a positive value" for i in range(65)]
        self.write("app.py", "".join(f'raise ValueError("{message}")\n' for message in messages))
        for limit in (None, 0, 1, 2, 60, 70):
            with self.subTest(limit=limit):
                options = [] if limit is None else ["--limit", str(limit)]
                result = self.run_detector("guard_pins.py", "--src", "app.py", *options)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("65 distinct guard literals in 1 source files; 65 contain", result.stdout)
                self.assertIn("   65  app.py", result.stdout)
                expected_limit = 60 if limit is None else limit
                rows = result.stdout.split(f"== first {expected_limit} unpinned\n", 1)[1].splitlines()
                self.assertEqual(
                    rows,
                    [f"app.py:{i + 1}  {message}" for i, message in enumerate(messages[:expected_limit])],
                )

    def test_census_limit_preserves_totals_and_bounds_each_detail_section(self):
        cases = "".join(
            f'<testcase name="skip_{i:02d}"><skipped message="reason_{i:02d}"/></testcase>'
            f'<testcase name="zero_{i:02d}" assertions="0"/>'
            for i in range(25)
        )
        self.write("r.xml", f"<testsuite>{cases}</testsuite>")
        for i in range(125):
            self.write(f"test_unseen_{i:03d}.py", "")
        for limit in (None, 0, 1, 2, 20, 30):
            with self.subTest(limit=limit):
                options = [] if limit is None else ["--limit", str(limit)]
                result = self.run_detector("junit_census.py", "r.xml", "--test-files", "test_*.py", *options)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("testcases 50  skipped 25  failed/errored 0", result.stdout)
                self.assertIn("skip reasons (25 distinct)", result.stdout)
                self.assertIn("zero assertions (25)", result.stdout)
                self.assertIn("never mentioned by any report (125 of 125)", result.stdout)
                expected_limit = 20 if limit is None else limit
                lines = result.stdout.splitlines()
                self.assertEqual(
                    [line.strip() for line in lines if line.startswith("    1  reason_")],
                    [f"1  reason_{i:02d}" for i in range(min(25, expected_limit))],
                )
                self.assertEqual(
                    [line.strip() for line in lines if line.startswith("         e.g. skip_")],
                    [f"e.g. skip_{i:02d}" for i in range(min(25, expected_limit))],
                )
                self.assertEqual(
                    [line.strip() for line in lines if line.startswith("  zero_")],
                    [f"zero_{i:02d}" for i in range(min(25, expected_limit))],
                )
                self.assertEqual(
                    [line.strip() for line in lines if line.startswith("  test_unseen_")],
                    [f"test_unseen_{i:03d}.py" for i in range(min(125, expected_limit * 5))],
                )

    def run_reach_probe(self, env):
        self.write(
            "test_cli.py",
            "import subprocess, sys\n\n"
            "def test_refusal():\n"
            "    code = \"import sys; sys.stderr.write('warn\\\\nrefused: bad id\\\\n'); sys.exit(3)\"\n"
            "    result = subprocess.run([sys.executable, '-c', code], capture_output=True)\n"
            "    assert result.returncode == 3\n"
            "    assert result.stderr == b'warn\\nrefused: bad id\\n'\n",
        )
        env = {**os.environ, **env, "PYTHONPATH": str(SCRIPTS), "PYTHONDONTWRITEBYTECODE": "1"}
        env.pop("PYTEST_ADDOPTS", None)
        return subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "pytest_reach_probe", "test_cli.py"],
            cwd=self.root,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )

    def test_reach_probe_truncates_its_output_once_per_session(self):
        out = self.root / "reach.jsonl"
        out.write_text('{"test": "stale::test", "program": "x", "rc": 1, "stderr_first": "", "stderr_last": ""}\n')
        for _ in range(2):
            result = self.run_reach_probe({"REACH_PROBE_OUT": str(out)})
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            rows = [json.loads(line) for line in out.read_text().splitlines()]
            self.assertEqual([row["test"] for row in rows], ["test_cli.py::test_refusal"])
            self.assertEqual(rows[0]["rc"], 3)
            self.assertEqual(rows[0]["stderr_first"], "warn")
            self.assertEqual(rows[0]["stderr_last"], "refused: bad id")

    def test_reach_probe_large_stderr_matches_splitlines_and_strip(self):
        import runpy

        refusal_lines = runpy.run_path(str(SCRIPTS / "pytest_reach_probe.py"))["_refusal_lines"]
        separators = "\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029"
        cases = [
            None, b"\xff", "", " \u2003" * 5000,
            " " * 8192 + "refused", "warning" + " " * 8192,
            "x" * 9000, "x" + " " * 8192 + "y",
            "x" + " " * 8192 + "\ny", "x\n" + " " * 8192 + "y",
            "x" * 4095, "x" * 4096, "x" * 4097,
        ]
        for separator in separators:
            for length in (399, 400, 401, 4095, 4096, 4097):
                cases.extend([
                    "a" * length + separator + "b" * length,
                    " \u2003" + "a " * length + separator + " " * length + "z",
                    " " * length + separator + "x\n" + " " * length,
                ])
        # Byte input must retain UTF-8 replacement semantics after decoding.
        cases.extend(value.encode("utf-8") + b"\xff" for value in list(cases) if isinstance(value, str))
        for index, value in enumerate(cases):
            with self.subTest(index=index):
                text = value.decode("utf-8", "replace") if isinstance(value, bytes) else value
                lines = [line.strip() for line in text.splitlines() if line.strip()] if isinstance(text, str) else []
                expected = (lines[0][:400], lines[-1][:400]) if lines else ("", "")
                self.assertEqual(refusal_lines(value), expected)

    def test_reach_probe_large_stderr_does_not_allocate_every_line(self):
        import runpy
        import tracemalloc

        refusal_lines = runpy.run_path(str(SCRIPTS / "pytest_reach_probe.py"))["_refusal_lines"]
        stderr = "warning: first\n" + "warning: retry simulated worker\n" * 40000 + "refused: bad id\n"
        # Input allocation is outside measurement, as communicate already owns it.
        tracemalloc.start()
        try:
            result = refusal_lines(stderr)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(result, ("warning: first", "refused: bad id"))
        self.assertLess(peak, 128 * 1024)

    def test_reach_probe_defaults_to_a_per_process_file_in_the_temp_directory(self):
        tmpdir = self.root / "tmp"
        tmpdir.mkdir()
        env = {"TMPDIR": str(tmpdir)}
        result = self.run_reach_probe({**env, "REACH_PROBE_OUT": ""})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        written = list(tmpdir.glob("reach-probe-*.jsonl"))
        self.assertEqual(len(written), 1, list(tmpdir.iterdir()))
        self.assertRegex(written[0].name, r"^reach-probe-\d+\.jsonl$")
        self.assertIn(f"reach probe rows: {written[0]}", result.stdout)
        self.assertEqual(len(written[0].read_text().splitlines()), 1)

    def test_reach_probe_append_failure_preserves_subprocess_result_and_signals_incomplete(self):
        out = self.root / "reach.jsonl"
        self.write(
            "conftest.py",
            "import os\n"
            "from pathlib import Path\n"
            "import pytest\n"
            "@pytest.fixture(autouse=True)\n"
            "def make_probe_destination_unwritable():\n"
            "    out = Path(os.environ['REACH_PROBE_OUT'])\n"
            "    out.unlink()\n"
            "    out.mkdir()\n",
        )
        result = self.run_reach_probe({"REACH_PROBE_OUT": str(out)})
        self.assertTrue(out.is_dir())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("1 passed", result.stdout)
        self.assertIn("reach probe evidence incomplete", result.stdout)
        self.assertIn("test_cli.py::test_refusal", result.stdout)

    @unittest.skipUnless(shutil.which("python3.10"), "python3.10 not installed")
    def test_duplicate_tests_refuses_old_python_with_a_message(self):
        self.write("test_valid.py", "def test_sum():\n    assert sum([1, 2]) == 3\n")
        result = subprocess.run(
            [shutil.which("python3.10"), str(SCRIPTS / "duplicate_tests.py"), "test_valid.py"],
            cwd=self.root,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stderr.strip(), "duplicate_tests: Python 3.11+ required")

    @unittest.skipUnless(shutil.which("python3.10"), "python3.10 not installed")
    def test_weak_negatives_refuses_old_python_with_a_message(self):
        self.write("test_valid.py", "def test_sum():\n    assert sum([1, 2]) == 3\n")
        result = subprocess.run(
            [shutil.which("python3.10"), str(SCRIPTS / "weak_negatives.py"), "test_valid.py"],
            cwd=self.root,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stderr.strip(), "weak_negatives: Python 3.11+ required")

    def test_valid_unique_test_is_a_successful_scan(self):
        self.write("test_valid.py", "def test_sum():\n    assert sum([1, 2]) == 3\n")
        result = self.run_detector("duplicate_tests.py", "test_valid.py", "--json", "--jobs", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["tests"], 1)
        self.assertEqual(report["groups"], [])
        self.assertTrue(report["input_complete"])

    def test_python_tests_in_every_statement_list_are_scanned(self):
        import ast
        import importlib.util

        spec = importlib.util.spec_from_file_location("weak_negatives", SCRIPTS / "weak_negatives.py")
        detector = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(detector)

        # The def search walks only these fields. In the running Python's AST
        # they are every field that holds a list of statements, except
        # handlers or match cases.
        listed = {
            field
            for cls in vars(ast).values()
            if isinstance(cls, type) and issubclass(cls, ast.AST) and cls.__doc__
            for kind, field in re.findall(r"(\w+)\* (\w+)", cls.__doc__.splitlines()[0])
            if kind in ("stmt", "excepthandler", "match_case")
        }
        self.assertEqual(listed, set(detector.STMT_LIST_FIELDS))

        def t(name, pad):
            return f"{pad}def test_{name}():\n{pad}    assert r.status_code == 400\n"

        blocks = [
            t("module", ""),
            "class Box:\n" + t("class", "    "),
            "def helper():\n" + t("function", "    "),
            "if x:\n" + t("if_body", "    ") + "else:\n" + t("if_orelse", "    "),
            "for i in y:\n" + t("for_body", "    ") + "else:\n" + t("for_orelse", "    "),
            "while x:\n" + t("while_body", "    ") + "else:\n" + t("while_orelse", "    "),
            "with x:\n" + t("with", "    "),
            "try:\n" + t("try_body", "    ") + "except E:\n" + t("try_handler", "    ")
            + "else:\n" + t("try_orelse", "    ") + "finally:\n" + t("try_finally", "    "),
            "match x:\n    case 1:\n" + t("match_case", "        "),
            "async def runner():\n" + t("async_function", "    ")
            + "    async for i in y:\n" + t("async_for_body", "        ")
            + "    else:\n" + t("async_for_orelse", "        ")
            + "    async with x:\n" + t("async_with", "        "),
        ]
        if sys.version_info >= (3, 11):
            blocks.append(
                "try:\n" + t("trystar_body", "    ") + "except* E:\n" + t("trystar_handler", "    ")
                + "else:\n" + t("trystar_orelse", "    ") + "finally:\n" + t("trystar_finally", "    ")
            )
        source = "\n".join(blocks)
        tree = ast.parse(source)
        expected = sorted(
            n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)
        )
        self.assertEqual(sorted(f.name for f in detector._functions(tree)), expected)
        self.assertEqual(source.count("def test_"), len([e for e in expected if e.startswith("test_")]))

        self.write("test_positions.py", source)
        result = self.run_detector("weak_negatives.py", "test_positions.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        found = sorted(re.findall(r"\[status-only\]  (test_\w+)", result.stdout))
        self.assertEqual(found, [e for e in expected if e.startswith("test_")])


if __name__ == "__main__":
    unittest.main()
