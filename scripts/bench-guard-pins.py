#!/usr/bin/env python3
"""Compare guard_pins.py with a base copy on identical inputs.

Usage:
  d=$(mktemp -d); git init -q "$d"
  git show origin/master:plugins/whetstone/skills/ia-writing-tests/scripts/guard_pins.py > "$d/base.py"
  python3 scripts/bench-guard-pins.py "$d/base.py"

Times main() in process, after loading both scripts. Each workload gets one warmup
per version, then interleaved ABBA runs. Every run must produce identical output.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import io
import os
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEAD = Path("plugins/whetstone/skills/ia-writing-tests/scripts/guard_pins.py")


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def invoke(module, args: list[str]) -> tuple[int, str, str]:
    previous = sys.argv
    out, err = io.StringIO(), io.StringIO()
    try:
        sys.argv = ["guard_pins.py", *args]
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = module.main()
    finally:
        sys.argv = previous
    return status, out.getvalue(), err.getvalue()


def generated(directory: Path, name: str, guards: int, tests: int, length: int) -> None:
    rng = random.Random(155)
    words = ["account", "request", "session", "payment", "inventory", "permission",
             "customer", "shipment", "response", "database", "token", "record"]

    def phrase(size: int) -> str:
        parts: list[str] = []
        total = 0
        while total < size:
            word = rng.choice(words) + " "
            parts.append(word)
            total += len(word)
        return "".join(parts)[:size].strip()

    source, checks = [], []
    for i in range(guards):
        body = f"{i:04d} " + phrase(length)
        kind = i % 3
        if kind == 0:
            literal = f"{{{body}}}"
        elif kind == 1:
            literal = f"{body} {{reason}}"
        else:
            middle = len(body) // 2
            literal = f"{body[:middle]}{{reason}}{body[middle:]}"
        source.append(f'raise ValueError(f"{literal}")\n')
        if i % 4 == 0:
            # Some guards are pinned by a complete or partial test message.
            checks.append(body[: min(len(body), 24)] if kind != 2 else body)
    for i in range(tests):
        checks.append(f"{i:05d} " + phrase(28))
    rng.shuffle(checks)
    (directory / f"{name}.py").write_text("".join(source), encoding="utf-8")
    (directory / f"test_{name}.py").write_text(
        "".join(f'assert "{check}"\n' for check in checks), encoding="utf-8"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("base", type=Path, help="base copy of guard_pins.py")
    parser.add_argument("--cycles", type=int, default=4, help="ABBA cycles (two runs per version each)")
    options = parser.parse_args()
    if options.cycles < 3:
        parser.error("--cycles must be at least 3")
    modules = {
        "base": load("guard_base", options.base.resolve()),
        "head": load("guard_head", ROOT / HEAD),
    }
    previous = Path.cwd()
    with tempfile.TemporaryDirectory(prefix="guard-pins-bench-") as temporary:
        directory = Path(temporary)
        subprocess.run(["git", "init", "-q", str(directory)], check=True)
        (directory / "repo-src").mkdir()
        (directory / "repo-tests").mkdir()
        for name in ("distiller.py", "skill_checks.py", "markdown_links.py"):
            shutil.copyfile(ROOT / "distillery/scripts" / name, directory / "repo-src" / name)
        for name in ("test_distiller.py", "test_skill_checks.py", "test_markdown_links.py"):
            shutil.copyfile(ROOT / "distillery/scripts" / name, directory / "repo-tests" / name)

        workloads: list[tuple[str, list[str]]] = [
            ("repository", ["--src", "repo-src/*.py", "--tests", "repo-tests/*.py"]),
            ("small", ["--src", "repo-src/skill_checks.py", "--tests", "repo-tests/test_skill_checks.py"]),
        ]
        for length in (32, 128, 512, 4096):
            # Keep the largest workload comparable by reducing the number of guards.
            count = 120 if length < 4096 else 24
            name = f"length{length}"
            generated(directory, name, count, 600, length)
            workloads.append((name, ["--src", f"{name}.py", "--tests", f"test_{name}.py"]))
        generated(directory, "large", 300, 2000, 80)
        workloads.append(("large", ["--src", "large.py", "--tests", "test_large.py"]))
        workloads.append(("threshold0", ["--src", "length128.py", "--tests", "test_length128.py",
                                          "--needle-min", "0"]))
        workloads.append(("threshold3", ["--src", "length128.py", "--tests", "test_length128.py",
                                          "--needle-min", "3"]))
        try:
            os.chdir(directory)
            print("workload  base median ms [min-max]  head median ms [min-max]  change  sha256")
            for name, args in workloads:
                expected = invoke(modules["base"], args)
                if expected[0] != 0 or invoke(modules["head"], args) != expected:
                    raise SystemExit(f"{name}: warmup failed or outputs differ")
                times: dict[str, list[float]] = {"base": [], "head": []}
                for _ in range(options.cycles):
                    for label in ("base", "head", "head", "base"):
                        start = time.perf_counter()
                        result = invoke(modules[label], args)
                        elapsed = (time.perf_counter() - start) * 1000
                        if result != expected:
                            raise SystemExit(f"{name}: outputs differ")
                        times[label].append(elapsed)
                base_ms = statistics.median(times["base"])
                head_ms = statistics.median(times["head"])
                digest = hashlib.sha256(repr(expected).encode()).hexdigest()[:12]
                cells = [
                    f"{statistics.median(times[label]):.2f} [{min(times[label]):.2f}-{max(times[label]):.2f}]"
                    for label in ("base", "head")
                ]
                print(f"{name}  {cells[0]}  {cells[1]}  {(head_ms / base_ms - 1) * 100:+.1f}% time  {digest}")
        finally:
            os.chdir(previous)
    return 0


if __name__ == "__main__":
    sys.exit(main())
