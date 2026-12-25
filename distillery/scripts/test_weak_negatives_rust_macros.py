"""Rust macro-marked tests must delimit the weak-negative scan."""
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
