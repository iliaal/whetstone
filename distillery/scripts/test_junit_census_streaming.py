"""Exercise the real JUnit census CLI, including its bounded XML retention."""

from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest


SCRIPT = Path(__file__).resolve().parents[2] / "plugins/whetstone/skills/ia-writing-tests/scripts/junit_census.py"


def census(tmp_path, *args, measure=False):
    script = str(SCRIPT)
    if measure:
        # Import first so the measurement is the census, not Python startup.
        wrapper = (
            "import runpy, sys, tracemalloc; "
            "sys.argv = sys.argv[1:]; main = runpy.run_path(sys.argv[0])['main']; "
            "tracemalloc.start(); status = main(); "
            "print(tracemalloc.get_traced_memory()[1], file=sys.stderr); "
            "sys.exit(status)"
        )
        command = [sys.executable, "-c", wrapper, script, *args]
    else:
        command = [sys.executable, script, *args]
    return subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, timeout=30)


@pytest.mark.parametrize("collection", [False, True])
def test_large_report_releases_parsed_cases_as_it_reads(tmp_path, collection):
    # Parameterized suites report distinct case IDs but the same source file.
    report = tmp_path / "report.xml"
    with report.open("w", encoding="utf-8") as stream:
        stream.write('<testsuite name="test_orders" file="test_orders.py">')
        for i in range(25000):
            name = f"test_order_{i}"
            stream.write(f'<testcase name="{name}" classname="test_orders" '
                         'file="test_orders.py" assertions="1"/>')
        stream.write("</testsuite>")
    (tmp_path / "test_orders.py").touch()
    args = ["report.xml", "--limit", "0"]
    if collection:
        args += ["--test-files", "test_orders.py"]
    result = census(tmp_path, *args, measure=True)
    assert result.returncode == 0, result.stderr
    assert "testcases 25000  skipped 0  failed/errored 0" in result.stdout
    assert "zero assertions (0)" in result.stdout
    if collection:
        assert "never mentioned by any report (0 of 1)" in result.stdout
    # A cleared but still attached Element per case exceeds this generous
    # parser-buffer budget, as does retaining labels for every explicit path.
    assert int(result.stderr.strip()) < 1_500_000


def test_nested_suites_preserve_case_details_and_file_evidence(tmp_path):
    for name in ("test_orders.py", "test_stock.py", "test_unseen.py"):
        (tmp_path / name).touch()
    report = tmp_path / "report.xml"
    report.write_text(
        '<testsuites><testsuite name="CI"><testsuite file="test_orders.py">'
        '<testcase classname="Orders" name="skipped" assertions="0">'
        '<skipped>  optional\n  service </skipped></testcase>'
        '<testcase classname="Orders" name="failure" assertions="0"><failure>different</failure></testcase>'
        '</testsuite><testsuite name="test_stock"><testcase classname="Stock" name="error">'
        '<error>unavailable</error></testcase><testcase classname="Stock" name="pass" assertions="1"/>'
        '</testsuite></testsuite></testsuites>', encoding="utf-8",
    )
    result = census(tmp_path, "report.xml", "--test-files", "test_*.py")
    assert result.returncode == 0, result.stderr
    assert "testcases 4  skipped 1  failed/errored 2" in result.stdout
    assert "    1  optional service" in result.stdout
    assert "e.g. Orders::skipped" in result.stdout
    assert "zero assertions (1)\n  Orders::failure" in result.stdout
    assert "never mentioned by any report (1 of 3)" in result.stdout
    assert result.stdout.rstrip().endswith("test_unseen.py")


def test_nested_case_preserves_original_preorder(tmp_path):
    # Nonstandard nested cases were accepted by the original iterator. Keep
    # their ordering and the parent's direct child result.
    (tmp_path / "nested.xml").write_text(
        '<testsuite><testcase name="outer" assertions="0">'
        '<testcase name="inner" assertions="0"><failure/></testcase>'
        '<failure/></testcase><testcase name="skipped"><skipped message="outer skipped"/></testcase></testsuite>',
        encoding="utf-8",
    )
    result = census(tmp_path, "nested.xml")
    assert result.returncode == 0, result.stderr
    assert "testcases 3  skipped 1  failed/errored 2" in result.stdout
    assert "e.g. skipped" in result.stdout
    assert "zero assertions (2)\n  outer\n  inner" in result.stdout


@pytest.mark.parametrize("bad", [
    "<testsuites><testsuite><testcase/></testsuite>",
    "<testsuite><testcase><failure></testcase></testsuite>",
    "<coverage><testsuite><testcase/></testsuite>",
])
def test_late_malformed_xml_never_prints_partial_census(tmp_path, bad):
    (tmp_path / "good.xml").write_text("<testsuite><testcase/></testsuite>")
    (tmp_path / "bad.xml").write_text(bad)
    result = census(tmp_path, "good.xml", "bad.xml")
    assert result.returncode == 2
    assert result.stdout == ""
    # Same parser error as full-tree parse, including the position.
    with pytest.raises(ET.ParseError) as exc:
        ET.parse(tmp_path / "bad.xml")
    assert result.stderr == f"junit_census: cannot read bad.xml: {exc.value}; audit input is incomplete\n"


def test_file_evidence_does_not_fall_back_to_labels_when_path_is_present(tmp_path):
    for name in ("test_orders.py", "test_stock.py", "test_returns.py", "test_unknown.py", "test_suite.py"):
        (tmp_path / name).touch()
    (tmp_path / "reports.xml").write_text(
        '<testsuites><testsuite file="test_orders.py" name="test_unknown.py">'
        '<testcase file="test_orders.py" classname="test_unknown" name="test_returns.py"/>'
        '<testcase file="missing.py" classname="test_unknown" name="test_returns.py"/>'
        '<testcase file="" classname="test_stock" name="param-1"/>'
        '<testcase classname="test_returns" name="param-2"/>'
        '</testsuite><testsuite name="test_suite.py"/></testsuites>', encoding="utf-8",
    )
    result = census(tmp_path, "reports.xml", "--test-files", "test_*.py")
    assert result.returncode == 0, result.stderr
    assert "never mentioned by any report (1 of 5)" in result.stdout
    assert result.stdout.rstrip().endswith("test_unknown.py")
