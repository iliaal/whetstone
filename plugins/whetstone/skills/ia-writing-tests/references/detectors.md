# Bundled scripts and their blind spots

Run them by their path in this skill's directory, from the root of the audited repository
(Python 3.11+, standard library only). `duplicate_tests.py` uses all cores unless `--jobs`
is given.

| Script | What a hit means |
|---|---|
| [weak_negatives.py](../scripts/weak_negatives.py) `<test globs>` | A refusal test may accept the wrong refusal |
| [duplicate_tests.py](../scripts/duplicate_tests.py) `<test globs> --json` | Tests with the same structure |
| [junit_census.py](../scripts/junit_census.py) `<report.xml> --test-files <glob>` | Skipped or never collected files; PHPUnit tests without assertions |
| [guard_pins.py](../scripts/guard_pins.py) `--src <glob> --tests <glob>` | Refusal text unmatched by any ≥12-char test literal (candidates) |
| [pytest_reach_probe.py](../scripts/pytest_reach_probe.py) | Which guard refused; runs the suite, so use a scratch copy ([stacks.md](./stacks.md)) |

Read before trusting any detector output. The detectors are discovery aids; their
results never bound the semantic audit.

## Exit status and completeness

All four static detectors (weak-negative, duplicate, guard, and junit census) return
status 2 when an input glob matches no file. The weak-negative and duplicate CLIs also
return 2 for other known incomplete input and can still print useful partial findings.
The census also returns 2 on an unreadable report or XML without a JUnit
`testsuite` or `testsuites` root. An empty JUnit suite is valid. For the reach probe,
inspect pytest's terminal summary for an incomplete-evidence diagnostic before using its report.
Run each detector's `--help` for its contract instead of reading the source.
Duplicate JSON includes `input_complete`, `unmatched_patterns`, `unsupported_files`,
`unparsed_files`, and `unrecognized_files`.

These describe known file-level omissions; `input_complete: true` does not prove every
test or syntax form was recognized. A zero-test file may be a helper or unsupported
syntax. Reconcile omissions with the inventory before proceeding.

## Known blind spots (require source review)

- An unrelated assertion, a printed exception, or a comment can make the weak-negative
  detector consider an error pinned. Status membership and some unittest assertions
  are not detected. JS/PHP/Rust parsing is heuristic; supported extensions do not imply
  complete framework syntax support.
- The guard scanner counts textual occurrences, including unused strings. Its unpinned
  total is not a coverage estimate or an estimate of defective tests.
- An explicit JUnit file path must match the inventory exactly or as a relative
  path on a trailing segment boundary. A record naming a different path cannot
  credit a file based on its class or basename. For records without a path, use
  qualified modules or unique short names and stems. Resolve ambiguous matches and
  suspected collection gaps with runner output.
- Duplicate detection does not resolve every fixture, provider, hook, or module mock.
  Same executed lines or body shape do not establish equivalent contracts. Statically
  inactive tests and expected failures appear separately and cannot substitute for
  ordinary active tests. The detector recognizes explicitly marked Python tests and
  cases, Rust `#[ignore]`, and JS/TS skip, todo, and expected-failure modifiers.
  Check the actual gate for computed marks, conditional skips, and focused tests.

- **Silent losses with exit status 0:** all four static scripts skip directories named
  `build`, `dist`, `target`, `vendor`, or `coverage`, also inside the test tree;
  `guard_pins.py` counts everything after the first `#[cfg(test)]` in a Rust file as
  tests. `weak_negatives.py` reads some JS/TS tests, such as `it.skipIf(...)(...)` or one with
  a variable as its title, as part of the test above them.
- The reach probe records no reason when stderr is not captured or is merged into stdout.

## Consolidation leads

Treat REDUNDANT/SUBSUMED/FOLD/PARAMETRIZE detector groups as separate consolidation
leads, not findings. Inspect setup and contract differences before merging. Preserve
distinct risks across unit, integration, and end-to-end layers. Report deletions and
LOC only when deletion or consolidation is part of the requested work. Apply the
test-deletion bar in [suite-audit.md](./suite-audit.md) before
recommending removal.
