#!/usr/bin/env python3
"""Census of a gate run's junit reports: skips by reason, unreported test files, zero-assertion tests.

Reads junit XML written by pytest (--junitxml), PHPUnit (--log-junit), Vitest
(--reporter=junit), jest-junit, or cargo-nextest. Pass --test-files to list test files
on disk that no report mentions. Match a reported path exactly or match a relative
path on a trailing segment boundary (a report rooted below the working directory).
For records without a path, try qualified modules and then unique bounded names or
stems. Colliding short names are reported separately.

Exit status 2 means known incomplete input: an unreadable report, an XML report
without a JUnit testsuite or testsuites root, or a --test-files glob that matched
no file. Output is still printed when a glob is unmatched.
"""

from __future__ import annotations

import argparse
import glob
import os
import posixpath
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from itertools import chain
from pathlib import Path

SKIP_DIRS = {
    "node_modules",
    "vendor",
    ".git",
    "target",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    "coverage",
    ".claude",
    ".next",
    ".turbo",
    ".worktrees",
}


def expand(patterns: list[str]) -> list[str]:
    """Glob, dropping dependency, build, and agent-worktree directories."""
    found = {f for p in patterns for f in glob.glob(p, recursive=True)}
    return sorted(f for f in found if Path(f).is_file() and not SKIP_DIRS.intersection(Path(f).parts))


def normalise(text: str) -> str:
    return text.replace("\\", "/").replace("::", "/").lower()


def bounded(candidate: str) -> re.Pattern[str]:
    """Match a path, name, or stem only where it is not part of a longer token."""
    return re.compile(rf"(?<![\w-]){re.escape(candidate)}(?![\w-])")


def alias_lengths(aliases: dict[str, set[str]]) -> dict[str, tuple[int, ...]]:
    """Index possible literal lengths by their first character."""
    lengths: dict[str, set[int]] = defaultdict(set)
    for alias in aliases:
        if alias:
            lengths[alias[0]].add(len(alias))
    return {first: tuple(sorted(sizes)) for first, sizes in lengths.items()}


_SHORT_BOUNDARY = re.compile(r"[^\w-]")


def short_matches(
    labels: tuple[str, ...], aliases: dict[str, set[str]], lengths: dict[str, tuple[int, ...]]
) -> set[str]:
    """Find all literal aliases with the same boundaries as bounded().

    Probe substrings at eligible starts and ends instead of running a regular
    expression for every filename on every label. Do not split labels into
    words: aliases may contain punctuation and overlapping aliases can both
    match (e.g. "order.test" and "test").
    """
    matches: set[str] = set()
    for label in labels:
        # Each non-word/non-hyphen character permits an end before it and a
        # start after it. Python's Unicode regex defines the original boundary.
        if "" in aliases and bounded("").search(label):
            matches.update(aliases[""])
        starts = chain((0,), (match.end() for match in _SHORT_BOUNDARY.finditer(label)))
        for start in starts:
            if start == len(label):
                continue
            for size in lengths.get(label[start], ()):
                end = start + size
                if end > len(label):
                    break
                if end == len(label) or _SHORT_BOUNDARY.match(label, end):
                    matches.update(aliases.get(label[start:end], ()))
    return matches


def path_key(text: str) -> str:
    return posixpath.normpath(os.path.normcase(text).replace("\\", "/").replace("::", "/"))


def qualified_matches(labels: tuple[str, ...], aliases: dict[str, set[str]]) -> set[str]:
    matches: set[str] = set()
    for label in labels:
        while "/" in label:
            if label in aliases:
                matches.update(aliases[label])
                break
            label = label.rsplit("/", 1)[0]
    return matches


def collection_evidence(
    files: list[str], mentions: set[tuple[str, tuple[str, ...]]]
) -> tuple[set[str], set[str]]:
    paths: dict[str, set[str]] = defaultdict(set)
    modules: dict[str, set[str]] = defaultdict(set)
    basenames: dict[str, set[str]] = defaultdict(set)
    stems: dict[str, set[str]] = defaultdict(set)
    working_dir = Path.cwd()
    for name in files:
        path = Path(name)
        absolute = Path(os.path.abspath(path))
        spellings = {absolute}
        if absolute.is_relative_to(working_dir):
            spellings.add(absolute.relative_to(working_dir))
        for spelling in spellings:
            key = path_key(spelling.as_posix())
            paths[key].add(name)
            if "/" in key:
                modules[normalise(str(spelling.with_suffix("")))].add(name)
        basenames[normalise(path.name)].add(name)
        stems[normalise(path.stem)].add(name)

    # Every trailing run of segments of every path key, so a report path rooted
    # below the working directory is one lookup instead of a scan of all keys.
    tails: dict[str, set[str]] = defaultdict(set)
    for key, names in paths.items():
        index = key.find("/")
        while index >= 0:
            tails[key[index + 1:]].update(names)
            index = key.find("/", index + 1)

    short_indexes = [(aliases, alias_lengths(aliases)) for aliases in (basenames, stems)]
    confirmed: set[str] = set()
    ambiguous: set[str] = set()
    for file, labels in mentions:
        if file:
            explicit = path_key(file)
            matches = paths.get(explicit, set())
            rootdir_relative = "/" in explicit and not re.match(r"^(?:[A-Za-z]:)?/", explicit)
            if not matches and rootdir_relative:
                matches = tails.get(explicit, set())
        else:
            short_labels = tuple(map(normalise, labels))
            matches = (
                qualified_matches(tuple(map(path_key, labels)), paths)
                or qualified_matches(tuple(label.replace(".", "/") for label in short_labels), modules)
            )
            if not matches:
                for aliases, lengths in short_indexes:
                    matches = short_matches(short_labels, aliases, lengths)
                    if matches:
                        break
        if len(matches) == 1:
            confirmed.update(matches)
        else:
            ambiguous.update(matches)
    return confirmed, ambiguous - confirmed



class InvalidJUnitRoot(ValueError):
    """A well-formed XML document whose root is not a JUnit suite."""


def report_elements(report: str):
    """Yield suite attributes and complete cases without retaining prior cases."""
    stack: list[ET.Element] = []
    case_depth = 0
    root_tag = None
    with open(report, "rb") as stream:
        for event, element in ET.iterparse(stream, events=("start", "end")):
            if event == "start":
                if not stack:
                    root_tag = element.tag
                stack.append(element)
                if root_tag in {"testsuite", "testsuites"} and element.tag == "testsuite":
                    yield element
                if element.tag == "testcase":
                    case_depth += 1
                continue

            if element.tag == "testcase":
                case_depth -= 1
                if not case_depth and root_tag in {"testsuite", "testsuites"}:
                    # Retain case children until the outer case is complete.
                    # The traversal also preserves preorder for nested cases.
                    yield from element.iter("testcase")
            stack.pop()
            if not case_depth:
                if stack:
                    stack[-1].remove(element)
                element.clear()

    if root_tag not in {"testsuite", "testsuites"}:
        raise InvalidJUnitRoot(root_tag)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("reports", nargs="+", help="junit XML files from the gate run")
    parser.add_argument(
        "--test-files",
        action="append",
        default=[],
        metavar="GLOB",
        help="glob (repeatable, ** allowed) of test files expected to be collected",
    )
    parser.add_argument(
        "--limit", type=int, default=20,
        help="detail row limit (non-negative; 0 hides details; unseen files use 5x)",
    )
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("--limit must be non-negative")

    total = skipped = failed = 0
    # Only the counts and displayed examples are needed after streaming.
    skip_counts: Counter[str] = Counter()
    skip_examples: dict[str, list[str]] = defaultdict(list)
    zero_count = 0
    zero_assertions: list[str] = []
    mentioned: set[tuple[str, tuple[str, ...]]] = set()
    counts_assertions = False

    for report in args.reports:
        try:
            for element in report_elements(report):
                if element.tag == "testsuite":
                    if args.test_files:
                        file = element.get("file", "")
                        mentioned.add((file, () if file else (element.get("name", ""),)))
                    continue
                case = element
                total += 1
                if args.test_files:
                    file = case.get("file", "")
                    # Explicit paths are the entire collection evidence; case labels
                    # are only consulted when no path is supplied.
                    mentioned.add((file, () if file else (case.get("classname", ""), case.get("name", ""))))
                skip = case.find("skipped")
                if skip is not None:
                    skipped += 1
                    reason = (skip.get("message") or skip.text or "(no reason)").strip()
                    reason = re.sub(r"\s+", " ", reason)[:200]
                    skip_counts[reason] += 1
                    if args.limit and skip_counts[reason] <= 3:
                        skip_examples[reason].append(
                            "::".join(p for p in (case.get("classname"), case.get("name")) if p)
                        )
                elif case.find("failure") is not None or case.find("error") is not None:
                    failed += 1
                if case.get("assertions") is not None:
                    counts_assertions = True
                if case.get("assertions") == "0" and skip is None:
                    zero_count += 1
                    if len(zero_assertions) < args.limit:
                        zero_assertions.append(
                            "::".join(p for p in (case.get("classname"), case.get("name")) if p)
                        )
        except (OSError, ET.ParseError) as error:
            print(f"junit_census: cannot read {report}: {error}; audit input is incomplete", file=sys.stderr)
            return 2
        except InvalidJUnitRoot as error:
            print(
                f"junit_census: {report}: expected a JUnit testsuite or testsuites root, "
                f"got {error.args[0]!r}; audit input is incomplete",
                file=sys.stderr,
            )
            return 2

    print(f"testcases {total}  skipped {skipped}  failed/errored {failed}")

    print(f"\n== skip reasons ({len(skip_counts)} distinct)")
    print("A reason that is constant in the gate environment (build profile, unset env var,")
    print("tool the gate never installs) makes every test under it dead in the gate.")
    for reason, count in skip_counts.most_common(args.limit):
        print(f"{count:5d}  {reason}")
        for ident in skip_examples[reason]:
            print(f"         e.g. {ident}")

    if counts_assertions:
        print(f"\n== executed tests reporting zero assertions ({zero_count})")
        for ident in zero_assertions:
            print(f"  {ident}")

    unmatched: list[str] = []
    if args.test_files:
        pattern_files = [(pattern, expand([pattern])) for pattern in args.test_files]
        files = sorted({name for _, names in pattern_files for name in names})
        unmatched = [pattern for pattern, names in pattern_files if not names]
        for pattern in unmatched:
            print(f"junit_census: unmatched pattern (no eligible files): {pattern}", file=sys.stderr)
        confirmed, ambiguous = collection_evidence(files, mentioned)
        unseen = sorted(set(files) - confirmed - ambiguous)
        print(f"\n== test files on disk never mentioned by any report ({len(unseen)} of {len(files)})")
        print("Check runner include/exclude config, naming conventions, and suite lists.")
        for name in unseen[: args.limit * 5]:
            print(f"  {name}")
        if ambiguous:
            print(f"\n== test files with collection ambiguous from short names ({len(ambiguous)})")
            print("Use a reporter with file paths or verify these files in the runner's collection listing.")
            for name in sorted(ambiguous)[: args.limit * 5]:
                print(f"  {name}")
    return 2 if unmatched else 0


if __name__ == "__main__":
    sys.exit(main())
