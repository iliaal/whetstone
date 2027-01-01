"""Compare eval_triggers with a base copy of distiller.py.

Usage from the repository root:
  d=$(mktemp -d)
  git show origin/master:distillery/scripts/distiller.py > "$d/distiller.py"
  python3 scripts/bench-trigger-batching.py "$d/distiller.py"

Prints median milliseconds and the minimum and maximum. Every run compares the
reports or exit codes of both versions. --differential also compares
generated successful and failing evaluations.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import random
import statistics
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # Both versions read the same repository patterns and fixtures.
    module.SKILL_PATTERNS_DEFAULT = ROOT / "plugins/whetstone/hooks/skill-patterns.sh"
    module.TRIGGER_FIXTURES_DIR = ROOT / "distillery/tests/fixtures/triggers"
    return module


def capture(fn):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            value = fn()
            status = ["ok", value]
        except SystemExit as exc:
            status = ["exit", exc.code]
        except Exception as exc:
            status = ["error", type(exc).__name__, str(exc)]
    return json.dumps([status, out.getvalue(), err.getvalue()], ensure_ascii=True)


def differential(base, head):
    rng = random.Random(1740)
    words = ["", "alpha", "beta", "skip", "12:34", "Émile", "a\rb", "nul\x00", "\u2028"]
    patterns = ["alpha", "^beta$", "alpha|beta", "^$", ".", "^.$", "", "alpha\nbeta",
                "[", "a{2,}", "-x", r"\bskip\b", "\x00", "\ud800"]
    cases = []
    for _ in range(200):
        groups = []
        for _ in range(2):
            groups.append([
                rng.choice([" ", "\n", "\n\n"]).join(
                    rng.choice(words) for _ in range(rng.randint(1, 4)))
                for _ in range(rng.randint(0, 5))
            ])
        if rng.random() < 0.1:
            group = rng.choice(groups)
            group.insert(rng.randrange(len(group) + 1), rng.choice([None, 3, "\ud800"]))
        cases.append((
            {"should_trigger": groups[0], "should_not_trigger": groups[1]},
            rng.choice(patterns), rng.choice(["", "skip", "^beta$", "[", "x\x00"]),
        ))
    cases += [
        ({"should_trigger": "aba", "should_not_trigger": ["alpha", "beta"]}, "a", ""),
        ({"should_trigger": None, "should_not_trigger": ["alpha", "beta"]}, "a", ""),
        ({"should_trigger": ["alpha", "beta"], "should_not_trigger": None}, "a", ""),
    ]
    counts = {}
    for i, (queries, pattern, negative) in enumerate(cases):
        outputs = [
            capture(lambda m=m: m.eval_triggers("test", queries, pattern=pattern, negative=negative))
            for m in (base, head)
        ]
        if outputs[0] != outputs[1]:
            raise SystemExit(f"differential case {i} differs:\n{outputs[0]}\n{outputs[1]}")
        kind = json.loads(outputs[0])[0][0]
        counts[kind] = counts.get(kind, 0) + 1
    print(f"differential: {len(cases)} cases, identical results and errors {counts}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("--cycles", type=int, default=3, help="ABBA cycles; each gives two runs per version")
    parser.add_argument("--differential", action="store_true")
    options = parser.parse_args()
    if options.cycles < 3:
        parser.error("--cycles must be at least 3")
    sys.path.insert(0, str(ROOT / "distillery/scripts"))
    modules = {
        "base": load("trigger_base", options.base.resolve()),
        "head": load("trigger_head", ROOT / "distillery/scripts/distiller.py"),
    }

    workloads = [("repository fixtures", lambda m: m.test_triggers())]

    def evaluation(positive, negative_queries, pattern, negative=""):
        queries = {"should_trigger": positive, "should_not_trigger": negative_queries}
        return lambda m: m.eval_triggers("test", queries, pattern=pattern, negative=negative)

    workloads.append(("single query", evaluation(["write a laravel controller"], [], "laravel")))
    for size in (32, 128, 512, 4096):
        text = "laravel " + "x" * (size - len("laravel "))
        workloads.append((f"2 queries, {size} bytes",
                          evaluation([text], ["y" * size], "laravel", "python")))
        workloads.append((f"20 queries, {size} bytes",
                          evaluation([text] * 10, ["y" * size] * 10, "laravel", "python")))
    workloads.append(("all misses", evaluation(["one", "two"] * 10, ["three"] * 10, "laravel", "python")))
    for lines in (1000, 4000, 8000):
        text = "\n".join(["laravel"] * lines)
        workloads.append((f"2 early-match queries, {lines} matching lines",
                          evaluation([text, text], [], "laravel")))
    for size in (65536, 262144):
        text = "laravel\n" + ("y" * size)
        workloads.append((f"2 long queries, {size}-byte tail",
                          evaluation([text, text], [], "laravel")))
    workloads.append(("invalid pattern, 20 queries",
                      evaluation(["one"] * 10, ["two"] * 10, "[")))

    print("workload | base median ms [min-max] | head median ms [min-max] | change")
    for name, fn in workloads:
        expected = capture(lambda: fn(modules["base"]))
        if capture(lambda: fn(modules["head"])) != expected:
            raise SystemExit(f"{name}: warmup outputs differ")
        times = {"base": [], "head": []}
        for _ in range(options.cycles):
            for label in ("base", "head", "head", "base"):
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    start = time.perf_counter()
                    try:
                        value = ["ok", fn(modules[label])]
                    except SystemExit as exc:
                        value = ["exit", exc.code]
                    elapsed = (time.perf_counter() - start) * 1000
                times[label].append(elapsed)
                status = json.loads(expected)[0]
                if json.loads(json.dumps(value)) != status:
                    raise SystemExit(f"{name}: outputs differ")
        b = statistics.median(times["base"])
        h = statistics.median(times["head"])
        cells = [
            f"{statistics.median(times[k]):.2f} [{min(times[k]):.2f}-{max(times[k]):.2f}]"
            for k in ("base", "head")
        ]
        print(f"{name} | {cells[0]} | {cells[1]} | {(h / b - 1) * 100:+.1f}% time", flush=True)

    if options.differential:
        differential(modules["base"], modules["head"])


if __name__ == "__main__":
    main()
