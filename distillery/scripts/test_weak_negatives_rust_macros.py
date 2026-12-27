"""Rust macro-marked tests must delimit the weak-negative scan."""
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest


DETECTOR = (
    Path(__file__).resolve().parents[2]
    / "plugins/whetstone/skills/ia-writing-tests/scripts/weak_negatives.py"
)


def scan(tmp_path, source):
    file = tmp_path / "test.rs"
    file.write_text(source, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(DETECTOR), file.name],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )
    return [
        (int(line.split(":", 2)[1].split()[0]), line.split("  [")[1].split("]")[0],
         line.split("]  ")[1].split("  -- ")[0])
        for line in result.stdout.splitlines()
        if "  [" in line
    ]


@pytest.mark.parametrize(
    "marker, function",
    [
        ("#[tokio::test]", "async fn weak() { assert!(run().await.is_err()); }"),
        ('#[tokio::test(flavor = "multi_thread", worker_threads = 2)]',
         "async fn weak() { assert!(run().await.is_err()); }"),
        ('#[tokio::test(\n    flavor = "multi_thread",\n    worker_threads = 2\n)]',
         "async fn weak() { assert!(run().await.is_err()); }"),
        ("#[async_std::test]", "async fn weak() { assert!(run().await.is_err()); }"),
        ('#[sqlx::test(fixtures("records"))]',
         "async fn weak(pool: PgPool) { assert!(run(pool).await.is_err()); }"),
        ("#[rstest]", "fn weak() { assert!(run().is_err()); }"),
        ('#[test_case(1; "first")]', "fn weak(n: i32) { assert!(run(n).is_err()); }"),
        ("#[quickcheck]", "fn weak(n: i32) -> bool { assert!(run(n).is_err()); true }"),
    ],
)
def test_recognized_macro_has_its_own_status_candidate(tmp_path, marker, function):
    assert scan(tmp_path, f"{marker}\n{function}\n") == [(1, "status-only", "weak")]


def test_mixed_markers_do_not_borrow_neighbor_details(tmp_path):
    source = """#[test]
fn plain_weak() { assert!(run().is_err()); }
#[tokio::test]
async fn async_detailed() { assert!(run().await.unwrap_err().to_string().contains("invalid row")); }
#[tokio::test]
async fn async_weak() { assert!(run().await.is_err()); }
#[test]
fn plain_detailed() { assert!(run().unwrap_err().to_string().contains("invalid row")); }
"""
    assert scan(tmp_path, source) == [(1, "status-only", "plain_weak"), (5, "status-only", "async_weak")]


@pytest.mark.parametrize(
    "source, expected",
    [
        ("#[should_panic]\n#[tokio::test]\nasync fn weak() { run().await; }\n", [(2, "should-panic", "weak")]),
        ("#[tokio::test]\n#[should_panic]\nasync fn weak() { run().await; }\n", [(1, "should-panic", "weak")]),
        ('#[should_panic(expected = "bad")]\n#[tokio::test]\nasync fn explicit() { run().await; }\n', []),
        ('#[tokio::test]\n#[should_panic(expected = "bad")]\nasync fn explicit() { run().await; }\n', []),
        ("#[test]\nfn plain() { assert!(run().is_err()); }\n", [(1, "status-only", "plain")]),
        ("#[tokio::not_test]\nasync fn helper() { assert!(run().await.is_err()); }\n", []),
        ("#[test_helper]\nfn helper() { assert!(run().is_err()); }\n", []),
    ],
)
def test_panic_attributes_and_non_test_markers(tmp_path, source, expected):
    assert scan(tmp_path, source) == expected


@pytest.fixture
def duplicate_detector(monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "duplicate_tests_rust_parity", DETECTOR.with_name("duplicate_tests.py"))
    detector = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, detector)
    spec.loader.exec_module(detector)
    return detector


@pytest.mark.parametrize("marker, declaration", [
    ("#[tokio::test]", "pub async fn weak()"),
    ("#[tokio::test]", "pub(crate) async fn weak()"),
    ("#[test]", "pub fn weak()"),
    ("#[test]", "pub (crate) fn weak()"),
    ("#[test_case(vec![1])]", "fn weak()"),
    ("#[test_case(vec![vec![1]])]", "fn weak()"),
    ('#[test_case(vec![1], "label"; "case")]', "fn weak()"),
    ('#[test_case("[")]', "fn weak()"),
    ('#[test_case("]")]', "fn weak()"),
    ('#[test_case(")]")]', "fn weak()"),
    ('#[test_case(")]", 1)]', "fn weak()"),
    ('#[rstest]\n#[case("]")]', "fn weak()"),
    ("#[test_case(vec![1])]\n#[case(vec![2])]", "fn weak()"),
    ("#[rstest]\n#[case([1, 2])]", "fn weak()"),
    ("#[test_case(vec![1])]\n#[should_panic]", "pub fn weak()"),
])
def test_rust_scanners_agree_on_real_declaration_forms(
        duplicate_detector, tmp_path, marker, declaration):
    source = f"{marker}\n{declaration} {{ assert!(run().is_err()); }}\n"
    tokens = [tok for tok in duplicate_detector.tokenize(source, "rs")
              if tok.kind != "comment"]
    assert [test.name for test in duplicate_detector.rust_tests(tokens)] == ["weak"]
    expected = [(1, "status-only", "weak")]
    if "#[should_panic]" in marker:
        expected.insert(0, (1, "should-panic", "weak"))
    assert scan(tmp_path, source) == expected


def test_new_declarations_bound_neighboring_tests(duplicate_detector, tmp_path):
    source = """#[test]
fn first() { assert!(run().is_err()); }
#[tokio::test]
pub async fn detailed() { assert!(run().await.unwrap_err().to_string().contains("invalid record")); }
#[test_case(vec![1])]
pub(crate) fn bracketed() { assert!(run().is_err()); }
#[test]
fn last() { assert!(run().unwrap_err().to_string().contains("invalid record")); }
"""
    tokens = [tok for tok in duplicate_detector.tokenize(source, "rs")
              if tok.kind != "comment"]
    assert [test.name for test in duplicate_detector.rust_tests(tokens)] == [
        "first", "detailed", "bracketed", "last"]
    assert scan(tmp_path, source) == [(1, "status-only", "first"), (5, "status-only", "bracketed")]


@pytest.mark.parametrize("source", [
    "#[test_helper(vec![1])]\npub fn helper() { assert!(run().is_err()); }",
    "#[tokio::not_test]\npub async fn helper() { assert!(run().is_err()); }",
    "#[cfg(test)]\npub fn helper() { assert!(run().is_err()); }",
])
def test_new_declarations_do_not_promote_helpers(duplicate_detector, tmp_path, source):
    tokens = [tok for tok in duplicate_detector.tokenize(source, "rs")
              if tok.kind != "comment"]
    assert duplicate_detector.rust_tests(tokens) == []
    assert scan(tmp_path, source) == []


def test_many_attributes_before_nonfunction_are_not_exponential(tmp_path):
    source = "#[test]\n" + "#[allow(dead_code)]\n" * 64 + "struct Helper;\n"
    file = tmp_path / "test.rs"
    file.write_text(source, encoding="utf-8")
    result = subprocess.run([sys.executable, str(DETECTOR), file.name],
                            cwd=tmp_path, capture_output=True, text=True,
                            check=True, timeout=5)
    assert "  [status-only]" not in result.stdout


@pytest.mark.parametrize("marker", [
    """#[rstest]
#[case('"')]""",
    r"""#[rstest]
#[case('\"', 1)]""",
    r"""#[rstest]
#[case(['"', '\\', '\'', ']'])]""",
    r"""#[rstest]
#[case::named(b'"', '\x22', '\u{22}')]""",
    """#[rstest]
#[case(PhantomData::<&'static str>, '"')]""",
    """#[test_case(vec![foo::<'a>()])]""",
    """#[rstest]
#[case(r#"embedded " ] then text"#)]""",
    """#[test_case(r#"embedded )] " then text"#; "named")]""",
    """#[test_case(vec![r##"embedded "# ] then text"##])]""",
    """#[rstest]
#[case(br#"embedded " ] then text"#, r##"other "# ]"##)]""",
    """#[rstest]
#[case(r"plain ] text", [r##"other "# ]"##])]""",
    """#[test_case("ordinary )] text"; "named")]""",
])
def test_rust_literals_preserve_test_boundaries(tmp_path, marker):
    # A later closing quote/bracket must not be consumed as part of the
    # attribute. A following detailed test must not mask this weak assertion.
    source = f'''{marker}
fn weak() {{ assert!(run().is_err()); let label = "close ]"; }}
#[test]
fn detailed() {{ assert!(run().unwrap_err().to_string().contains("bad")); }}
'''
    assert scan(tmp_path, source) == [(1, "status-only", "weak")]


def test_later_assert_message_does_not_hide_test_declaration(tmp_path):
    # The second test checks error detail, but its declaration
    # must still delimit the previous test rather than borrowing its detail.
    source = """#[test]
fn first() { assert!(run().is_err()); }
#[rstest]
#[case('"')]
fn second(#[case] value: char) {
    assert!(run().is_err(), "close ]");
    assert!(run().unwrap_err().to_string().contains("bad"));
}
"""
    assert scan(tmp_path, source) == [(1, "status-only", "first")]


def test_raw_literals_do_not_promote_helper(tmp_path):
    source = '''#[test_helper(r#"embedded )] " then text"#)]
fn helper() { assert!(run().is_err()); }
'''
    assert scan(tmp_path, source) == []


@pytest.mark.parametrize("assertion", [
    'assert!(run().is_err(), "expected rejection");',
    'assert!(run().is_err(), "still accepted {}", value);',
    'assert!(run().is_err(),);',
    'assert![run().is_err(), "expected rejection"];',
    'assert!{run().is_err(), "expected rejection"};',
    'assert!(\n    run_with(1, nested(2, [3, 4])).is_err(),\n    "failed to reject"\n);',
    'assert!(run(r#"embedded ) , ]"#).is_err() /* note */, "expected rejection");',
    'assert!(run(/* outer /* nested */ comment */ 3).is_err(), "expected rejection");',
    'assert!(run::<Vec<A>, fn() -> B>().is_err(), "expected rejection");',
    'assert!(<Value as Convert<A, B>>::run().is_err(), "expected rejection");',
    'assert ! (run().is_err ( ), "expected rejection");',
    'assert!(run().is_err() // refusal\n, "expected rejection");',
])
def test_rust_status_only_assertion_with_diagnostic(tmp_path, assertion):
    source = f"#[test]\nfn weak() {{ {assertion} }}\n"
    assert scan(tmp_path, source) == [(1, "status-only", "weak")]


@pytest.mark.parametrize("assertion", [
    'assert!(check(run().is_err(), "expected rejection"));',
    'assert!(check(run().is_err(), "expected rejection"), "check failed");',
    'assert!(!run().is_err(), "expected success");',
    'assert!(run().is_err() && guard(), "expected rejection");',
    'assert!(n < limit, "diagnostic {} {}", run().is_err(), 0);',
    'assert!(guard(), "diagnostic {}", { assert!(run().is_err(), "nested"); 1 });',
    'let example = r#"assert!(run().is_err(), "expected rejection");"#;',
    '// assert!(run().is_err(), "expected rejection");\nlet x = 1;',
    '/* outer /* nested */ assert!(run().is_err(), "expected rejection"); */ let x = 1;',
    'assert!(run().is_err(), "expected rejection"); assert_eq!(run().unwrap_err().code(), Code::Bad);',
])
def test_rust_status_message_does_not_promote_nonstatus_or_detailed_test(tmp_path, assertion):
    source = f"#[test]\nfn control() {{ {assertion} }}\n"
    assert scan(tmp_path, source) == []


def test_rust_message_assertions_and_neighbor_details(tmp_path):
    source = '''#[test]
fn weak() { assert!(run().is_err(), "expected rejection"); }
#[test]
fn detailed() { assert!(run().unwrap_err().to_string().contains("bad")); }
'''
    assert scan(tmp_path, source) == [(1, "status-only", "weak")]


def test_rust_diagnostic_scan_handles_deep_delimiters(tmp_path):
    nested = "f(" * 120 + "run().is_err(), 0" + ")" * 120
    source = (
        "#[test]\nfn control() { assert!(" + nested + ', "not a direct status"); }\n'
        "#[test]\nfn weak() { assert!(run().is_err() "
        + "/* nested " * 128 + "*/ " * 128 + ', "expected rejection"); }\n'
    )
    file = tmp_path / "test.rs"
    file.write_text(source, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(DETECTOR), file.name], cwd=tmp_path,
        capture_output=True, text=True, check=True, timeout=5,
    )
    assert "  [status-only]  weak " in result.stdout
    assert "  [status-only]  control " not in result.stdout
