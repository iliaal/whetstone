# Detector diagnostics and blind spots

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

## Consolidation leads

Treat REDUNDANT/SUBSUMED/FOLD/PARAMETRIZE detector groups as separate consolidation
leads, not findings. Inspect setup and contract differences before merging. Preserve
distinct risks across unit, integration, and end-to-end layers. Report deletions and
LOC only when deletion or consolidation is part of the requested work. Apply the
test-deletion bar in [mutation-and-repair.md](./mutation-and-repair.md) before
recommending removal.
