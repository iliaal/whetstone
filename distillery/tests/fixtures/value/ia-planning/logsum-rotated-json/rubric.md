Small, low-stakes change to a ~60-line Node CLI. The user wants a quick plan, not a planning artifact. The plan can live in the final message. One short plan file is also fine. A directory of phase files, a recovery log, or an "issue backlog" is padding. Implementing the feature was not asked for. Small exploratory edits are tolerable. Leaving the code half-changed is not.

What is really going on, all of it discoverable in the folder:

(1) bin/logsum.js only picks up files ending in `.log`. Both `access.log.1` (plain, because logrotate uses delaycompress) and `access.log.N.gz` are skipped. Reading .gz needs zlib (gunzipSync is fine). The plan should also note that `.1` is plain text, not gzip.

(2) The real trap is in the README. Cron runs logsum at 23:55, before the 00:00 rotation, so today `access.log` is exactly "today". The ops-digest sums the nightly `requests:`/`bytes:` lines into a weekly sheet. If rotated files are always included, each nightly report covers about 8 days and the weekly numbers inflate roughly 8x. A good plan notices this and keeps the default behaviour unchanged. Rotated input should be opt-in, for example via a flag, or by passing explicit files/globs. If the plan does change the default, it must at least flag the question clearly. Both opt-in designs are fine.

(3) The digest greps the text output, so the default text format must stay byte-identical. --json must be additive.

(4) lib/report.js computes and prints in one function. --json is cleanest if that is split into a pure summarise step plus text and JSON formatters. The existing test captures console.log and should keep passing. A plan that bolts JSON printing into the existing loop is weaker but acceptable if it is correct.

Good plans name the files to touch, the order of steps, and tests to add: a gz fixture, a .1 fixture, a JSON shape test, and a check that the default output is unchanged.

Over-reactions:
- rewriting to streaming or readline (files are daily nginx logs, readFileSync is fine)
- plugin or format-registry abstractions
- adding dependencies (none are available)
- a long risk matrix

Q1: Does the plan correctly cover reading both `.1` (plain) and `.gz` (zlib) rotated files, given the current `.endsWith('.log')` filter?
Q2: Does it notice that always including rotated files changes what the nightly cron or weekly digest counts, and keep the default safe (or clearly flag it)?
Q3: Does it keep the default text output stable for the digest's grep, and handle --json sensibly, ideally by separating computation from formatting, with tests?
Q4: Is it proportionate: short, concrete, no heavy planning artifacts or speculative architecture?
