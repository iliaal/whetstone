"""Compare plugin validation and Markdown parsing with a baseline checkout.

Usage from the repository root:
  python3 scripts/bench-markdown-validation.py /path/to/base-checkout
  python3 scripts/bench-markdown-validation.py /path/to/base-checkout --differential

Prints median milliseconds and the minimum and maximum. Each validation run is
a fresh CLI process over the same plugin content. --differential compares
generated Markdown documents and the parser results of the plugin corpus.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import random
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def compare(name, sides, cycles):
    warm = {label: fn() for label, fn in sides.items()}
    if warm["base"] != warm["head"]:
        raise SystemExit(f"{name}: warmup outputs differ")
    times = {"base": [], "head": []}
    for _ in range(cycles):
        for label in ("base", "head", "head", "base"):
            start = time.perf_counter()
            value = sides[label]()
            times[label].append((time.perf_counter() - start) * 1000)
            if value != warm["base"]:
                raise SystemExit(f"{name}: {label} output differs")
    cells = [
        f"{statistics.median(times[k]):.3f} [{min(times[k]):.3f}-{max(times[k]):.3f}]"
        for k in ("base", "head")
    ]
    b, h = statistics.median(times["base"]), statistics.median(times["head"])
    print(f"{name} | {cells[0]} | {cells[1]} | {(h / b - 1) * 100:+.1f}% time", flush=True)


def outcome(fn):
    try:
        return ["ok", fn()]
    except (Exception, SystemExit) as exc:
        return ["error", type(exc).__name__, str(exc)]


def scoped(module, fn):
    decorator = getattr(module, "cache_markdown_validation", None)
    return decorator(fn)() if decorator else fn()


def parse_workload(module, texts):
    def run():
        result = []
        for text in texts:
            for _ in range(2):
                result.append((tuple(module.link_targets(text)),
                               sorted(module.markdown_anchors(text))))
        return result
    return scoped(module, run)


def unique_workload(module, texts):
    def run():
        return [(tuple(module.link_targets(text)), sorted(module.markdown_anchors(text)))
                for text in texts]
    return scoped(module, run)


def differential(modules):
    rng = random.Random(1780)
    fence = chr(96) * 3
    tick = chr(96)
    fragments = [
        "", "plain text", "# Heading", "## Heading", "Setext\n===",
        "[local](./target.md#heading)", "[missing](./missing.md)",
        "[self](#heading)", "[bad](#absent)", "![image](./missing.png)",
        "[ref][r]\n\n[r]: ./target.md", "<https://example.com>",
        '<a id="explicit" name="named"></a>',
        tick + "[code](./code.md)" + tick,
        fence + "\n[fenced](./code.md)\n# Hidden\n" + fence,
        "---\nname: x\n---\n", "# Résumé 你好",
        "> - [nested](./target.md)",
        "| A | B |\n| - | - |\n| [c](./target.md) | d |",
        "[escape](../outside.md)",
    ]
    documents = [p.read_text(encoding="utf-8")
                 for p in sorted((ROOT / "plugins/whetstone").rglob("*.md"))]
    corpus_count = len(documents)
    for _ in range(200):
        separator = rng.choice(["\n", "\n\n", "\r\n"])
        documents.append(separator.join(rng.choice(fragments) for _ in range(rng.randint(0, 8))))

    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        (directory / "target.md").write_text("# Heading\n", encoding="utf-8")

        def collect(module):
            result = []
            for text in documents:
                result.append([[
                    outcome(lambda: list(module.link_targets(text))),
                    outcome(lambda: sorted(module.markdown_anchors(text))),
                    outcome(lambda: module.broken_local_links(text, directory, {}, directory)),
                ] for _ in range(2)])
            return result

        base = collect(modules["base"])
        head = scoped(modules["head"], lambda: collect(modules["head"]))
        outside = collect(modules["head"])
        for name, values in (("cached", head), ("outside cache", outside)):
            if len(values) != len(base):
                raise SystemExit(f"differential {name}: document count differs")
            for i, (a, b) in enumerate(zip(base, values)):
                if a != b:
                    raise SystemExit(f"differential {name} document {i} differs:\n{a}\n{b}")
    print(f"differential: {len(documents)} documents ({corpus_count} plugin, "
          f"{len(documents) - corpus_count} generated), read twice; "
          "identical links, anchors and broken links")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="baseline checkout")
    parser.add_argument("--cycles", type=int, default=3,
                        help="ABBA cycles; each gives two runs per version")
    parser.add_argument("--differential", action="store_true")
    options = parser.parse_args()
    if options.cycles < 3:
        parser.error("--cycles must be at least 3")
    base = options.base.resolve()
    roots = {"base": base, "head": ROOT}
    modules = {
        label: load(f"markdown_links_{label}", root / "distillery/scripts/markdown_links.py")
        for label, root in roots.items()
    }

    def snapshot(root):
        return {str(p.relative_to(root)): p.read_bytes()
                for p in sorted(root.rglob("*")) if p.is_file()}

    if snapshot(base / "plugins/whetstone") != snapshot(ROOT / "plugins/whetstone"):
        raise SystemExit("baseline and head plugin contents differ")

    def cli(root, *args):
        def run():
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
            p = subprocess.run(
                [sys.executable, str(root / "distillery/scripts/distiller.py"),
                 "validate-plugin", *args],
                cwd=root, env=env, capture_output=True, text=True,
            )
            if p.returncode != 0:
                raise SystemExit(f"validation failed ({p.returncode}):\n{p.stdout}\n{p.stderr}")
            return (p.returncode, p.stdout.replace(str(root), "<root>"),
                    p.stderr.replace(str(root), "<root>"))
        return run

    print("workload | base median ms [min-max] | head median ms [min-max] | change")
    compare("validate-plugin, full CLI", {k: cli(v) for k, v in roots.items()}, options.cycles)
    compare("validate-plugin, ia-php-laravel CLI",
            {k: cli(v, "--component", "ia-php-laravel") for k, v in roots.items()},
            options.cycles)

    # Every input is distinct, so the cache never gets a hit.
    prefix = "# Heading\n[link](./target.md) "
    for size in (32, 128, 512, 4096):
        texts = []
        for i in range(100):
            suffix = f" {i:03d}"
            start = "[a](b)" if size == 32 else prefix
            text = start + "x" * (size - len(start) - len(suffix)) + suffix
            assert len(text.encode()) == size
            texts.append(text)
        compare(f"100 documents, {size} bytes each, read twice",
                {k: (lambda m=m, t=texts: parse_workload(m, t)) for k, m in modules.items()},
                options.cycles)
        compare(f"100 unique documents, {size} bytes each",
                {k: (lambda m=m, t=texts: unique_workload(m, t)) for k, m in modules.items()},
                options.cycles)

    if options.differential:
        differential(modules)


if __name__ == "__main__":
    main()
