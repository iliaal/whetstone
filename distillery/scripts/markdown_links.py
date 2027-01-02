"""Validate local Markdown links using CommonMark parsing and GitHub anchors."""

import argparse
import os
import re
import sys
import unicodedata
from contextvars import ContextVar
from functools import lru_cache, wraps
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

REPO_ROOT = Path(__file__).resolve().parents[2]

# Only the parsed content is cached; filesystem checks still run for every link.
_validation_cache = ContextVar("markdown_validation_cache", default=None)


def cache_markdown_validation(fn):
    """Reuse parsed Markdown content during one validation run."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = _validation_cache.set({"links": {}, "anchors": {}})
        try:
            return fn(*args, **kwargs)
        finally:
            _validation_cache.reset(token)
    return wrapper


@lru_cache(maxsize=1)
def _parser():
    try:
        from markdown_it import MarkdownIt
    except ImportError as exc:
        raise SystemExit(
            "Markdown link validation requires markdown-it-py. "
            "Install distillery/requirements.txt before running validation."
        ) from exc
    return MarkdownIt("commonmark").enable(["table", "strikethrough"])


def link_targets(text):
    caches = _validation_cache.get()
    if caches is not None:
        links = caches["links"]
        if text not in links:
            links[text] = tuple(_link_targets(text))
        yield from links[text]
        return
    yield from _link_targets(text)


def _link_targets(text):
    def visit(tokens):
        for token in tokens:
            if token.type == "link_open":
                yield token.attrGet("href")
            elif token.type == "image":
                yield token.attrGet("src")
            if token.children:
                yield from visit(token.children)

    yield from visit(_parser().parse(_without_frontmatter(text)))


def _without_frontmatter(text):
    # The closing fence can be the very next line in an empty header.
    return re.sub(r"\A---\r?\n.*?^(?:---|\.\.\.)[ \t]*(?:\r?\n|\Z)",
                  "", text, count=1, flags=re.S | re.M)


def _heading_slug(text):
    # Keep literal underscores and repeated spaces; only Markdown formatting disappears.
    return "".join(
        char for char in text.lower()
        if char in " -" or unicodedata.category(char) in {
            "Lu", "Ll", "Lt", "Lm", "Lo", "Mn", "Mc", "Me", "Nd", "Nl", "Pc"
        }
    ).replace(" ", "-")


class _Anchors(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.anchors = set()
        # Each assigned heading slug stores the next suffix to try if that
        # slug is encountered as the base of another heading.
        self.heading_suffixes = {}
        self.heading = None
        self.heading_text = []
        self.code_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"pre", "code"}:
            self.code_depth += 1
        if tag == "a" and not self.code_depth:
            self.anchors.update(value for key, value in attrs if key in {"id", "name"} and value)
        if re.fullmatch(r"h[1-6]", tag) and not self.code_depth:
            self.heading = tag
            self.heading_text = []

    def handle_endtag(self, tag):
        if tag == self.heading:
            original = _heading_slug("".join(self.heading_text))
            slug = original
            suffix = self.heading_suffixes.get(original)
            if suffix is not None:
                slug = f"{original}-{suffix}"
                while slug in self.heading_suffixes:
                    suffix += 1
                    slug = f"{original}-{suffix}"
                self.heading_suffixes[original] = suffix + 1
            self.heading_suffixes[slug] = 1
            self.anchors.add(slug)
            self.heading = None
        if tag in {"pre", "code"}:
            self.code_depth = max(0, self.code_depth - 1)

    def handle_data(self, data):
        if self.heading:
            self.heading_text.append(data)


def markdown_anchors(text):
    caches = _validation_cache.get()
    if caches is not None:
        anchors = caches["anchors"]
        if text not in anchors:
            anchors[text] = _markdown_anchors(text)
        return set(anchors[text])
    return _markdown_anchors(text)


def _markdown_anchors(text):
    parser = _Anchors()
    parser.feed(_parser().render(_without_frontmatter(text)))
    parser.close()
    return parser.anchors


def _resolve_skill_target(path, bundle, active_links=frozenset()):
    """Walk unnormalized components because a copied bundle must supply every step."""
    if not path.is_relative_to(bundle):
        raise ValueError("path outside its skill bundle")
    current = bundle
    for part in path.relative_to(bundle).parts:
        if part == "..":
            if current == bundle:
                raise ValueError("path outside its skill bundle")
            current = current.parent
            continue
        current = current / part
        if current.is_symlink():
            target = current.readlink()
            if target.is_absolute():
                raise ValueError("absolute symlink in its skill bundle")
            if current in active_links:
                raise ValueError("cyclic symlink in its skill bundle")
            current = _resolve_skill_target(current.parent / target, bundle, active_links | {current})
    return current


def broken_local_links(text, base_dir, anchor_cache=None, repo_root=None):
    """Return broken links, including links outside a standalone skill bundle."""
    cache = anchor_cache if anchor_cache is not None else {}
    repo_root = repo_root or REPO_ROOT
    absolute_repo_root = Path(os.path.abspath(repo_root))
    skills_dir = absolute_repo_root / "plugins/whetstone/skills"
    source_dir = Path(os.path.abspath(base_dir))
    skill_bundle = None
    resolved_bundle = None
    if source_dir != skills_dir and source_dir.is_relative_to(skills_dir):
        skill_name = source_dir.relative_to(skills_dir).parts[0]
        skill_bundle = skills_dir / skill_name
        resolved_bundle = skill_bundle.resolve()
    broken = []
    local_anchors = None
    for target in link_targets(text):
        parts = urlsplit(target)
        if parts.scheme or parts.netloc:
            continue
        path = unquote(parts.path)
        fragment = unquote(parts.fragment)
        if not path:
            if fragment:
                if local_anchors is None:
                    local_anchors = markdown_anchors(text)
                if fragment not in local_anchors:
                    broken.append((target, "missing fragment"))
            continue
        check_exists = "." in Path(path).name or "/" in path
        if not check_exists and skill_bundle is None:
            continue
        if skill_bundle is None:
            candidate = repo_root / path.lstrip("/") if path.startswith("/") else base_dir / path
            resolved = candidate.resolve()
        else:
            candidate = absolute_repo_root / path.lstrip("/") if path.startswith("/") else source_dir / path
            try:
                resolved = _resolve_skill_target(candidate, skill_bundle).resolve()
            except ValueError as exc:
                broken.append((target, str(exc)))
                continue
            if not resolved.is_relative_to(resolved_bundle):
                broken.append((target, "path outside its skill bundle"))
                continue
        if not check_exists:
            continue
        markdown = resolved.suffix.lower() in {".md", ".markdown", ".mdown", ".mkdn"}
        resource = path.startswith(("./references/", "./scripts/"))
        # resolve() (and the bundle walk) can erase a missing or non-directory
        # component followed by "..", including inside a symlink target. Check
        # the original filesystem path before using the normalized target.
        if not candidate.exists() or ((markdown or resource) and not resolved.is_file()):
            broken.append((target, "missing file"))
        elif fragment and markdown:
            if resolved not in cache:
                cache[resolved] = markdown_anchors(resolved.read_text(encoding="utf-8"))
            if fragment not in cache[resolved]:
                broken.append((target, "missing fragment"))
    return list(dict.fromkeys(broken))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("paths", type=Path, nargs="+")
    args = parser.parse_args()
    files = set()
    for path in args.paths:
        if not path.exists():
            parser.error(f"path does not exist: {path}")
        files.update(path.rglob("*.md") if path.is_dir() else [path])
    if not files:
        parser.error("no Markdown files found in the requested paths")
    cache = {}
    errors = 0
    for path in sorted(files):
        for target, reason in broken_local_links(path.read_text(encoding="utf-8"), path.parent, cache, args.repo_root):
            print(f"  ERROR: {path} links to {reason}: {target}")
            errors += 1
    return int(errors > 0)


if __name__ == "__main__":
    sys.exit(main())
