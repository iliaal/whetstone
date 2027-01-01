#!/usr/bin/env python3
"""Compare external skill/agent repos against the whetstone plugin.

Catalogs skills and agents from three supported repo layouts — (1) `skills/`
and `agents/` at the repo root, (2) `plugins/<name>/skills|agents/`, and
(3) `categories/<name>/<agent>.md` — finds overlaps with our plugin, and
generates a structured markdown comparison report. Commands and other layouts
are not scanned. A populated plugin layout does not require a manifest. The local inventory
scans the checkout with the same layouts, regardless of its directory name.

Fresh scans require at least one path, and every supplied path must be an
existing directory. Missing or invalid paths fail preflight before either
cache or the output report is changed; directories with no supported
components remain valid inputs. This preflight does not protect against paths
disappearing during a scan.
With `--report-only`, the script skips the external scan and reuses the cached
external catalog and the list of repositories scanned. Legacy component-only
caches still load but cannot identify zero-component repositories; scan again
to restore that inventory. Older scripts require a fresh scan after switching
back because they cannot read the new external cache. Report-only mode still
rescans Whetstone and refreshes `ours.json` once the external cache loads. A
missing or invalid external cache leaves both the local catalog and report alone.

Usage:
    # Compare all repos in a directory
    python3 scripts/compare-repos.py ../repos/

    # Compare a single repo
    python3 scripts/compare-repos.py ../repos/superpowers

    # Reuse the external catalog and rescan Whetstone
    python3 scripts/compare-repos.py --report-only

    # Show catalog without comparison
    python3 scripts/compare-repos.py --catalog ../repos/agent-skills

    # Filter to skills only or agents only
    python3 scripts/compare-repos.py --type skills ../repos/
    python3 scripts/compare-repos.py --type agents ../repos/
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import stat
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent / "plugins" / "whetstone"
CACHE_DIR = Path(__file__).resolve().parent.parent / ".compare-cache"
REPORT_DIR = Path(__file__).resolve().parent.parent / "reports"


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class Component:
    """A skill or agent found in a repo."""
    kind: str  # "skill" or "agent"
    name: str
    repo: str
    path: str
    description: str = ""
    keywords: list[str] = field(default_factory=list)
    frontmatter: dict = field(default_factory=dict)
    line_count: int = 0
    has_references: bool = False
    reference_files: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# YAML frontmatter parser (no external deps)
# ---------------------------------------------------------------------------

_FM_RE = re.compile(r"\A---[ \t]*\r?\n(.*?)^---[ \t]*(?:\r?\n|\Z)",
                    re.DOTALL | re.MULTILINE)


def parse_frontmatter(text: str) -> dict:
    """Parse simple fields, flattening block scalars for catalog display."""
    m = _FM_RE.match(text)
    if not m:
        return {}
    result = {}
    lines = m.group(1).splitlines()
    index = 0
    root_indent = None
    while index < len(lines):
        line = lines[index]
        indent = len(line) - len(line.lstrip())
        line = line.strip()
        index += 1
        if not line or line.startswith("#"):
            continue
        if ":" in line:
            # Catalog fields belong to the root mapping. Nested metadata must
            # not overwrite name/description; consistently indented roots are valid.
            if root_indent is None:
                root_indent = indent
            if indent != root_indent:
                continue
            key, _, val = line.partition(":")
            val = val.strip()
            if re.fullmatch(r"[|>](?:[1-9][+-]?|[+-][1-9]?)?(?:\s+#.*)?", val):
                # Consume the body before parsing another field: a colon in
                # description prose is not a new frontmatter key.
                parts = []
                while index < len(lines):
                    part = lines[index]
                    if part.strip() and len(part) - len(part.lstrip()) <= indent:
                        break
                    parts.append(part.strip())
                    index += 1
                val = " ".join(part for part in parts if part)
            else:
                val = val.strip('"').strip("'")
            result[key.strip()] = val
    return result


# A literal first-character set lets re skip non-candidate positions.
# Keep Unicode case folding, including Kelvin K and long s.
_KEYWORD_LINE_RE = re.compile(
    r"[tTkKpPK](?i:(?:(?<=t)rigger|(?<=k)eyword|(?<=p)attern)s?)[:\s]+(.+)"
)
_KEYWORD_PUNCT_RE = re.compile(r"[^a-z0-9]")


def extract_keywords(text: str, name: str) -> list[str]:
    """Extract likely keywords from skill/agent content."""
    keywords = set()
    # Name parts
    for part in name.replace("-", " ").split():
        if len(part) > 2:
            keywords.add(part.lower())

    # Look for ## headings
    for m in re.finditer(r"^##\s+(.+)$", text, re.MULTILINE):
        heading = m.group(1).strip().lower()
        for word in heading.split():
            word = _KEYWORD_PUNCT_RE.sub("", word)
            if len(word) > 3:
                keywords.add(word)

    # Look for trigger/keyword sections
    for m in _KEYWORD_LINE_RE.finditer(text):
        for word in m.group(1).split(","):
            word = word.strip().strip('"').strip("'").lower()
            if 2 < len(word) < 30:
                keywords.add(word)

    return sorted(keywords)


# ---------------------------------------------------------------------------
# Repo scanners — handle different directory structures
# ---------------------------------------------------------------------------

def scan_skills_dir(skills_dir: Path, repo_name: str) -> list[Component]:
    """Scan a skills/ directory for SKILL.md files."""
    components = []
    if not skills_dir.is_dir():
        return components

    for skill_dir in sorted(skills_dir.iterdir()):
        if not skill_dir.is_dir():
            continue
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            continue

        text = skill_md.read_text(encoding="utf-8", errors="replace")
        fm = parse_frontmatter(text)
        lines = text.splitlines()

        # Find reference files
        ref_files = []
        for f in skill_dir.rglob("*"):
            if f.is_file() and f.name != "SKILL.md" and f.suffix in (".md", ".txt"):
                ref_files.append(str(f.relative_to(skill_dir)))

        comp = Component(
            kind="skill",
            name=skill_dir.name,
            repo=repo_name,
            path=str(skill_md.relative_to(skill_dir.parent.parent)),
            description=fm.get("description", ""),
            keywords=extract_keywords(text, skill_dir.name),
            frontmatter=fm,
            line_count=len(lines),
            has_references=bool(ref_files),
            reference_files=ref_files,
        )
        components.append(comp)
    return components


def scan_agents_dir(agents_dir: Path, repo_name: str) -> list[Component]:
    """Scan an agents/ directory for agent .md files."""
    components = []
    if not agents_dir.is_dir():
        return components

    for item in sorted(agents_dir.rglob("*.md")):
        if not item.is_file():
            continue
        text = item.read_text(encoding="utf-8", errors="replace")
        fm = parse_frontmatter(text)
        lines = text.splitlines()

        name = item.stem
        comp = Component(
            kind="agent",
            name=name,
            repo=repo_name,
            path=str(item.relative_to(agents_dir.parent)),
            description=fm.get("description", ""),
            keywords=extract_keywords(text, name),
            frontmatter=fm,
            line_count=len(lines),
        )
        components.append(comp)
    return components


def has_repo_layout(path: Path, *, include_agents: bool = True) -> bool:
    """Recognize supported layouts without requiring a Git checkout."""
    plugins_dir = path / "plugins"
    return (
        (path / ".claude-plugin").exists()
        or ((path / "skills").is_dir() and any((path / "skills").glob("*/SKILL.md")))
        or (include_agents and (path / "agents").is_dir()
            and any(item.is_file() for item in (path / "agents").rglob("*.md")))
        or (plugins_dir.is_dir() and (
            any(plugins_dir.rglob("plugin.json"))
            or any(item.is_file() for item in plugins_dir.glob("*/skills/*/SKILL.md"))
            or any(item.is_file() for item in plugins_dir.glob("*/agents/**/*.md"))
        ))
        or (path / "categories").is_dir()
    )


def scan_repo(repo_path: Path) -> list[Component]:
    """Scan supported layouts, recording paths relative to the repository root."""
    repo_name = repo_path.name
    components = []

    # Structure 1: skills/ and agents/ at root (superpowers, agent-skills, anthropic/skills)
    components.extend(scan_skills_dir(repo_path / "skills", repo_name))
    components.extend(scan_agents_dir(repo_path / "agents", repo_name))

    # Structure 2: plugins/<name>/skills/ and plugins/<name>/agents/ (wshobson, our plugin)
    plugins_dir = repo_path / "plugins"
    if plugins_dir.is_dir():
        for plugin_dir in sorted(plugins_dir.iterdir()):
            if not plugin_dir.is_dir():
                continue
            plugin_name = f"{repo_name}/{plugin_dir.name}"
            plugin_components = scan_skills_dir(plugin_dir / "skills", plugin_name)
            plugin_components.extend(scan_agents_dir(plugin_dir / "agents", plugin_name))
            for component in plugin_components:
                component.path = str(plugin_dir.relative_to(repo_path) / component.path)
            components.extend(plugin_components)

    # Structure 3: categories/<name>/<agent>.md (awesome-claude-code-subagents)
    categories_dir = repo_path / "categories"
    if categories_dir.is_dir():
        for cat_dir in sorted(categories_dir.iterdir()):
            if not cat_dir.is_dir():
                continue
            # A category's README.md lists its agents and is not one.
            category_components = [c for c in scan_agents_dir(cat_dir, f"{repo_name}/{cat_dir.name}")
                                   if c.name.lower() != "readme"]
            for component in category_components:
                component.path = str(categories_dir.relative_to(repo_path) / component.path)
            components.extend(category_components)

    return components


# ---------------------------------------------------------------------------
# Similarity matching
# ---------------------------------------------------------------------------

def strip_ia_prefix(name: str) -> str:
    """Drop a leading `ia-` prefix so ours (`ia-debugging`) matches theirs (`debugging`).

    The plugin namespaces every component `ia-*` (v4.0.0 rename); external repos
    don't. Without this, exact-name matching never fires across the boundary.
    """
    return name[3:] if name.startswith("ia-") else name


SimilarityFeatures = tuple[str, set[str], set[str]]


def similarity_features(component: Component) -> SimilarityFeatures:
    """Prepare the name and keyword sets once for this comparison."""
    name = strip_ia_prefix(component.name)
    words = set(name.replace("-", " ").replace("_", " ").lower().split())
    return name, words, set(component.keywords)


def jaccard_similarity(a: set[str], b: set[str]) -> float:
    """Number of shared terms divided by the number of distinct terms."""
    shared = len(a & b)
    return shared / (len(a) + len(b) - shared) if shared else 0.0


def combined_similarity(
    ours: SimilarityFeatures,
    theirs: SimilarityFeatures,
) -> float:
    """Weighted combination of name and keyword similarity."""
    ours_name, ours_words, ours_keywords = ours
    theirs_name, theirs_words, theirs_keywords = theirs
    # Exact names (after removing ia-) keep their case-sensitive bonus.
    ns = 1.0 if ours_name == theirs_name else jaccard_similarity(ours_words, theirs_words)
    ks = jaccard_similarity(ours_keywords, theirs_keywords)
    return 0.6 * ns + 0.4 * ks


# ---------------------------------------------------------------------------
# Comparison engine
# ---------------------------------------------------------------------------

@dataclass
class Match:
    """A potential overlap between our component and an external one."""
    ours: Component
    theirs: Component
    similarity: float
    size_ratio: float  # theirs.line_count / ours.line_count


def find_overlaps(
    our_components: list[Component],
    external_components: list[Component],
    threshold: float = 0.15,
) -> list[Match]:
    """Find overlapping components above similarity threshold."""
    matches = []
    external_by_kind: dict[str, list[tuple[Component, SimilarityFeatures]]] = {}
    # For small catalogs a linear scan is cheaper than building postings.
    use_index = threshold > 0 and len(external_components) >= 128
    postings: dict[str, tuple[dict[str, list[int]], dict[str, list[int]], dict[str, list[int]]]] = {}
    for theirs in external_components:
        features = similarity_features(theirs)
        same_kind = external_by_kind.setdefault(theirs.kind, [])
        if use_index:
            name, words, keywords = features
            position = len(same_kind)
            index = postings.get(theirs.kind)
            if index is None:
                index = postings[theirs.kind] = ({}, {}, {})
            names, name_words, kw = index
            names.setdefault(name, []).append(position)
            for term in words:
                name_words.setdefault(term, []).append(position)
            for term in keywords:
                kw.setdefault(term, []).append(position)
        same_kind.append((theirs, features))
    for ours in our_components:
        same_kind = external_by_kind.get(ours.kind)
        if not same_kind:
            continue
        our_features = similarity_features(ours)
        pairs = same_kind
        if use_index:
            # Only exact names or shared terms can score above zero.
            name, words, keywords = our_features
            names, name_words, kw = postings[ours.kind]
            candidates = set(names.get(name, ()))
            for term in words:
                candidates.update(name_words.get(term, ()))
            for term in keywords:
                candidates.update(kw.get(term, ()))
            if len(candidates) != len(same_kind):
                # Preserve catalog order for ties, including duplicate entries.
                pairs = (same_kind[i] for i in sorted(candidates))
        for theirs, their_features in pairs:
            sim = combined_similarity(our_features, their_features)
            if sim >= threshold:
                size_ratio = theirs.line_count / max(ours.line_count, 1)
                matches.append(Match(ours=ours, theirs=theirs, similarity=sim, size_ratio=size_ratio))

    # Sort by similarity descending
    matches.sort(key=lambda m: m.similarity, reverse=True)
    return matches


def find_unmatched(
    external_components: list[Component],
    our_components: list[Component],
    overlaps: list[Match],
    threshold: float = 0.15,
) -> list[Component]:
    """Find gaps using overlaps from the same catalogs and threshold."""
    # A baseline score of zero counts as covered at nonpositive thresholds,
    # even if the local catalog has no component of the same kind.
    if threshold <= 0:
        return []

    our_names = {(c.kind, strip_ia_prefix(c.name)) for c in our_components}
    matched_ids = {id(match.theirs) for match in overlaps}
    return [
        ext for ext in external_components
        if id(ext) not in matched_ids and (ext.kind, strip_ia_prefix(ext.name)) not in our_names
    ]


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------

def generate_report(
    our_components: list[Component],
    external_by_repo: dict[str, list[Component]],
    matches: list[Match],
    unmatched: list[Component],
    filter_kind: str | None = None,
) -> str:
    """Generate a report; type filtering does not change layout recognition."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        f"# Repo Comparison Report",
        f"",
        f"Generated: {now}",
        f"",
        f"## Our Plugin Inventory",
        f"",
    ]

    our_filtered = [c for c in our_components if not filter_kind or c.kind == filter_kind]
    for kind in ["skill", "agent"]:
        items = [c for c in our_filtered if c.kind == kind]
        if not items:
            continue
        lines.append(f"### {kind.title()}s ({len(items)})")
        lines.append("")
        lines.append(f"| Name | Lines | References | Keywords (sample) |")
        lines.append(f"|------|------:|:----------:|-------------------|")
        for c in sorted(items, key=lambda x: x.name):
            kw = ", ".join(c.keywords[:5])
            ref = "yes" if c.has_references else "-"
            lines.append(f"| {c.name} | {c.line_count} | {ref} | {kw} |")
        lines.append("")

    # External repos summary
    lines.append("## External Repos Scanned")
    lines.append("")
    for repo_name, components in sorted(external_by_repo.items()):
        filtered = [c for c in components if not filter_kind or c.kind == filter_kind]
        skills = [c for c in filtered if c.kind == "skill"]
        agents = [c for c in filtered if c.kind == "agent"]
        if not components:
            lines.append(f"- **{repo_name}**: 0 components (layout not recognized)")
        else:
            lines.append(f"- **{repo_name}**: {len(skills)} skills, {len(agents)} agents")
    lines.append("")

    # Overlaps
    # Discovery already deduplicates resolved repository paths. Display names
    # and relative component paths can still coincide across distinct repos.
    filtered_matches = [m for m in matches if not filter_kind or m.ours.kind == filter_kind]
    lines.append(f"## Overlapping Components ({len(filtered_matches)} matches)")
    lines.append("")

    if filtered_matches:
        lines.append("| Ours | Theirs | Repo | Sim | Our Lines | Their Lines | Ratio |")
        lines.append("|------|--------|------|----:|----------:|------------:|------:|")
        for m in filtered_matches:
            lines.append(
                f"| {m.ours.name} | {m.theirs.name} | {m.theirs.repo} "
                f"| {m.similarity:.2f} | {m.ours.line_count} | {m.theirs.line_count} "
                f"| {m.size_ratio:.1f}x |"
            )
        lines.append("")

    # High-similarity matches (likely same skill/agent)
    high_matches = [m for m in filtered_matches if m.similarity >= 0.5]
    if high_matches:
        lines.append("### High-Similarity Matches (>=0.50)")
        lines.append("")
        lines.append("These are likely the same or very similar components. Compare in detail.")
        lines.append("")
        for m in high_matches:
            lines.append(f"- **{m.ours.name}** vs **{m.theirs.name}** ({m.theirs.repo})")
            lines.append(f"  - Similarity: {m.similarity:.2f}")
            lines.append(f"  - Size: {m.ours.line_count} vs {m.theirs.line_count} lines ({m.size_ratio:.1f}x)")
            lines.append(f"  - Our path: `{m.ours.path}`")
            lines.append(f"  - Their path: `{m.theirs.path}`")
            if m.ours.description and m.theirs.description:
                lines.append(f"  - Our desc: {m.ours.description[:100]}")
                lines.append(f"  - Their desc: {m.theirs.description[:100]}")
            lines.append("")

    # Unmatched external components (potential gaps)
    filtered_unmatched = [c for c in unmatched if not filter_kind or c.kind == filter_kind]
    lines.append(f"## Unmatched External Components ({len(filtered_unmatched)} items)")
    lines.append("")
    lines.append("These exist in external repos but have no counterpart in our plugin.")
    lines.append("")

    if filtered_unmatched:
        # Group by repo
        by_repo: dict[str, list[Component]] = {}
        for c in filtered_unmatched:
            by_repo.setdefault(c.repo, []).append(c)

        for repo_name, components in sorted(by_repo.items()):
            lines.append(f"### {repo_name}")
            lines.append("")
            lines.append("| Kind | Name | Lines | Description |")
            lines.append("|------|------|------:|-------------|")
            for c in sorted(components, key=lambda x: (x.kind, x.name)):
                desc = c.description[:80] + "..." if len(c.description) > 80 else c.description
                lines.append(f"| {c.kind} | {c.name} | {c.line_count} | {desc} |")
            lines.append("")

    # Statistics
    lines.append("## Statistics")
    lines.append("")
    total_ext = sum(len(v) for v in external_by_repo.values())
    lines.append(f"- Our components: {len(our_filtered)}")
    lines.append(f"- External components scanned: {total_ext}")
    lines.append(f"- Overlapping matches: {len(filtered_matches)}")
    lines.append(f"- High-similarity (>=0.50): {len(high_matches)}")
    lines.append(f"- Unmatched external: {len(filtered_unmatched)}")
    lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Cache for incremental runs
# ---------------------------------------------------------------------------

def save_catalog(components: list[Component], cache_path: Path, *,
                 scanned_repos: list[str] | None = None) -> None:
    """Replace the JSON cache only after the complete catalog has been written."""
    data = []
    for c in components:
        data.append({
            "kind": c.kind,
            "name": c.name,
            "repo": c.repo,
            "path": c.path,
            "description": c.description,
            "keywords": c.keywords,
            "line_count": c.line_count,
            "has_references": c.has_references,
            "reference_files": c.reference_files,
        })
    payload = data if scanned_repos is None else {
        "version": 1, "scanned_repos": scanned_repos, "components": data,
    }
    data_bytes = json.dumps(payload, indent=2).replace("\n", os.linesep).encode("utf-8")
    _replace_output(cache_path, data_bytes, label="Catalog")


def load_catalog(cache_path: Path) -> tuple[list[Component], list[str] | None]:
    """Load component catalog from JSON cache."""
    data = json.loads(cache_path.read_text())
    scanned_repos = None
    if isinstance(data, dict):
        version = data.get("version")
        scanned_repos = data.get("scanned_repos")
        if (type(version) is not int or version != 1
                or not isinstance(scanned_repos, list)
                or not all(isinstance(name, str) and name for name in scanned_repos)):
            raise ValueError(f"Invalid repository catalog metadata: {cache_path}")
        data = data.get("components")
    if not isinstance(data, list):
        raise ValueError(f"Catalog components must be a JSON array: {cache_path}")
    components = []
    for index, row in enumerate(data, start=1):
        if not isinstance(row, dict):
            raise ValueError(f"Catalog component {index} must be an object")
        for name in ("kind", "name", "repo", "path"):
            if not isinstance(row.get(name), str):
                raise ValueError(f"Catalog component {index}: {name} must be a string")
        if row["kind"] not in ("skill", "agent"):
            raise ValueError(f"Catalog component {index}: kind must be skill or agent")
        description = row.get("description", "")
        keywords = row.get("keywords", [])
        line_count = row.get("line_count", 0)
        has_references = row.get("has_references", False)
        reference_files = row.get("reference_files", [])
        if not isinstance(description, str):
            raise ValueError(f"Catalog component {index}: description must be a string")
        if type(line_count) is not int or line_count < 0:
            raise ValueError(f"Catalog component {index}: line_count must be a non-negative integer")
        if not isinstance(has_references, bool):
            raise ValueError(f"Catalog component {index}: has_references must be a boolean")
        for name, values in (("keywords", keywords), ("reference_files", reference_files)):
            if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
                raise ValueError(f"Catalog component {index}: {name} must be an array of strings")
        components.append(Component(
            kind=row["kind"], name=row["name"], repo=row["repo"], path=row["path"],
            description=description, keywords=keywords, line_count=line_count,
            has_references=has_references, reference_files=reference_files,
        ))
    return components, scanned_repos


def catalog_text(text: str) -> str:
    """Escape legacy filesystem bytes in display text, not in cached fields."""
    return text.encode("utf-8", errors="backslashreplace").decode("utf-8")


def write_report(path: Path, report: str) -> None:
    """Encode before opening output, then replace a completed report."""
    # Linux filenames can round-trip through JSON with surrogateescape.
    # Display those bytes as escapes without changing ordinary Unicode.
    data = report.replace("\n", os.linesep).encode("utf-8", errors="backslashreplace")
    _replace_output(path, data, label="Report")


def _replace_output(path: Path, data: bytes, *, label: str) -> None:
    """Publish a complete sibling file, preserving the existing file mode."""
    path = path.resolve()
    try:
        mode = path.stat().st_mode
    except FileNotFoundError:
        mode = None
    if mode is not None and not stat.S_ISREG(mode):
        raise OSError(f"{label} output is not a regular file: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as directory:
        temporary = Path(directory) / "output"
        if temporary.write_bytes(data) != len(data):
            raise OSError(f"Incomplete {label.lower()} write: {path}")
        if mode is not None:
            temporary.chmod(stat.S_IMODE(mode))
        temporary.replace(path)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare external repos against whetstone plugin"
    )
    parser.add_argument(
        "repos",
        nargs="*",
        help="Path(s) to external repo(s) or directory containing repos",
    )
    parser.add_argument(
        "--catalog",
        action="store_true",
        help="Show catalog only, no comparison",
    )
    parser.add_argument(
        "--report-only",
        action="store_true",
        help="Reuse the cached external catalog and rescan Whetstone",
    )
    parser.add_argument(
        "--type",
        choices=["skills", "agents"],
        help="Filter to skills or agents only",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.15,
        help="Finite similarity threshold for matches (default: 0.15)",
    )
    parser.add_argument(
        "--output",
        help="Output file path (default: reports/comparison-YYYY-MM-DD.md)",
    )
    args = parser.parse_args()
    if not math.isfinite(args.threshold):
        parser.error("--threshold must be finite")

    # Reject invalid inputs before refreshing either cache or a report. An
    # empty directory is valid; a missing path is not an empty repository.
    if not args.report_only:
        if not args.repos:
            print("Provide repo path(s) or use --report-only", file=sys.stderr)
            sys.exit(1)
        for repo in args.repos:
            if not Path(repo).is_dir():
                parser.error(f"Repository path is not a directory: {repo}")

    filter_kind = {"skills": "skill", "agents": "agent"}.get(args.type) if args.type else None

    scanned_repo_names: list[str] | None = None
    if args.report_only:
        external_cache = CACHE_DIR / "external.json"
        try:
            external_components, scanned_repo_names = load_catalog(external_cache)
        except FileNotFoundError:
            print("No cached external catalog. Run without --report-only first.", file=sys.stderr)
            sys.exit(1)
        except (OSError, ValueError) as exc:
            parser.error(f"Cannot reuse external catalog: {exc}. Run without --report-only to rebuild it.")

    print("Scanning our plugin...", file=sys.stderr)
    our_components = scan_repo(PLUGIN_ROOT.parent.parent)
    print(f"  Found {len(our_components)} components", file=sys.stderr)
    save_catalog(our_components, CACHE_DIR / "ours.json")

    if not args.report_only:
        repo_paths: list[Path] = []
        for r in args.repos:
            p = Path(r).resolve()
            if not p.exists():
                print(f"Path not found: {p}", file=sys.stderr)
                continue
            if not p.is_dir():
                continue
            # Two nested checkouts suggest a collection only if the input
            # itself is not already a checkout (including a linked worktree).
            is_checkout = (p / ".git").exists()
            if not is_checkout and sum(
                sub.is_dir() and (sub / ".git").exists() for sub in p.iterdir()
            ) >= 2:
                is_repo = False
            else:
                # A collection may have an unsupported repo named agents with
                # only README files. Use sibling repo evidence in that case,
                # but retain direct agent archives with bundled example repos.
                agents_dir = p / "agents"
                has_agent_files = any(item.is_file() and item.name.lower() != "readme.md"
                                      for item in agents_dir.rglob("*.md"))
                allow_agents = is_checkout or not (
                    (agents_dir / ".git").exists() or has_repo_layout(agents_dir)
                    or (not has_agent_files
                        and any((sub / ".git").exists() or has_repo_layout(sub)
                                for sub in p.iterdir()
                                if sub.is_dir() and not sub.name.startswith(".")))
                )
                is_repo = has_repo_layout(p, include_agents=allow_agents)
            if is_repo:
                repo_paths.append(p)
                # With only an unversioned agent layout, real agent files do not
                # disambiguate a direct archive from a collection with siblings.
                # Keep both rather than silently dropping either catalog.
                if (not is_checkout and allow_agents and has_agent_files
                        and not has_repo_layout(p, include_agents=False)):
                    repo_paths.extend(
                        sub for sub in sorted(p.iterdir())
                        if sub.is_dir() and sub.name != "agents"
                        and not sub.name.startswith(".") and has_repo_layout(sub)
                    )
            else:
                for sub in sorted(p.iterdir()):
                    if sub.is_dir() and not sub.name.startswith("."):
                        repo_paths.append(sub)

        unique_paths: dict[Path, Path] = {}
        for path in repo_paths:
            unique_paths.setdefault(path.resolve(), path)
        repo_paths = list(unique_paths.values())

        external_components: list[Component] = []
        for repo_path in repo_paths:
            print(f"Scanning {repo_path.name}...", file=sys.stderr)
            components = scan_repo(repo_path)
            print(f"  Found {len(components)} components", file=sys.stderr)
            external_components.extend(components)

        # Keeps 0-component repos in the report as "layout not recognized".
        scanned_repo_names = [p.name for p in repo_paths]

        save_catalog(external_components, CACHE_DIR / "external.json",
                     scanned_repos=scanned_repo_names)

    if args.catalog:
        # Filter display only; the complete cache supports later --type choices.
        for c in sorted(external_components, key=lambda x: (x.repo, x.kind, x.name)):
            if filter_kind and c.kind != filter_kind:
                continue
            kind_marker = "S" if c.kind == "skill" else "A"
            print(catalog_text(f"[{kind_marker}] {c.repo}/{c.name} ({c.line_count} lines)"))
            if c.description:
                print(catalog_text(f"    {c.description[:100]}"))
        return

    external_by_repo: dict[str, list[Component]] = {}
    if scanned_repo_names:
        for repo_name in scanned_repo_names:
            external_by_repo.setdefault(repo_name, [])
    for c in external_components:
        repo_key = c.repo.split("/")[0] if "/" in c.repo else c.repo
        external_by_repo.setdefault(repo_key, []).append(c)

    print("Finding overlaps...", file=sys.stderr)
    matches = find_overlaps(our_components, external_components, threshold=args.threshold)
    print(f"  Found {len(matches)} matches", file=sys.stderr)

    unmatched = find_unmatched(external_components, our_components, matches, threshold=args.threshold)
    print(f"  Found {len(unmatched)} unmatched external components", file=sys.stderr)

    report = generate_report(our_components, external_by_repo, matches, unmatched, filter_kind)

    if args.output:
        out_path = Path(args.output)
    else:
        date_str = datetime.now().strftime("%Y-%m-%d")
        out_path = REPORT_DIR / f"comparison-{date_str}.md"

    write_report(out_path, report)
    print(f"\nReport written to {out_path}", file=sys.stderr)

    our_skills = len([c for c in our_components if c.kind == "skill"])
    our_agents = len([c for c in our_components if c.kind == "agent"])
    ext_skills = len([c for c in external_components if c.kind == "skill"])
    ext_agents = len([c for c in external_components if c.kind == "agent"])
    high = len([m for m in matches if m.similarity >= 0.5])
    print(f"\nSummary:")
    print(f"  Ours: {our_skills} skills, {our_agents} agents")
    print(f"  External: {ext_skills} skills, {ext_agents} agents")
    print(f"  Overlaps: {len(matches)} total, {high} high-similarity")
    print(f"  Gaps: {len(unmatched)} unmatched external components")


if __name__ == "__main__":
    main()

