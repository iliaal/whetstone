#!/usr/bin/env python3
"""Flag negative tests whose assertion cannot tell which guard refused.

Each hit is a candidate for Ineffective for the claim (a test that may pass without
reaching the guard it names). Confirm hits with a reach probe or a mutation check before acting on them.

Kinds:
  status-only      asserts a nonzero exit code or 4xx/5xx status and nothing that names
                   the refusal (message, error type plus message, validation key, body)
  or-alternative   accepts either of two messages, so the earlier guard satisfies it
  bare-throw       expects a generic exception type (or any error, in JS) with no message
                   or matcher, and nothing else in the test names the refusal
  should-panic     Rust #[should_panic] with no expected = "..."

Languages by extension: .py (AST), .rs, .php (PHPUnit and Pest), .js/.jsx/.ts/.tsx/.mjs/.cjs/.mts/.cts.
"""

from __future__ import annotations

import argparse
import ast
import glob
import re
import sys
from bisect import bisect_right
from collections import Counter
from itertools import accumulate, chain
from pathlib import Path

if sys.version_info < (3, 11):
    print("weak_negatives: Python 3.11+ required", file=sys.stderr)
    sys.exit(2)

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


Hit = tuple[str, int, str, str, str]
KINDS = ("status-only", "or-alternative", "bare-throw", "should-panic")

GENERIC_ERRORS = {
    "Exception",
    "BaseException",
    "RuntimeException",
    "RuntimeError",
    "InvalidArgumentException",
    "LogicException",
    "ValueError",
    "TypeError",
    "KeyError",
    "AssertionError",
    "OSError",
    "SystemExit",
    "CalledProcessError",
    "ValidationException",
    "HttpException",
    "AuthorizationException",
    "AuthenticationException",
    "QueryException",
    "Throwable",
    "Error",
    "ErrorException",
    "UnexpectedValueException",
    "DomainException",
}
PY_STATUS_ATTRS = {"returncode", "status_code", "exit_code", "status", "rc", "code"}
PY_DETAIL_WORDS = re.compile(
    r"stderr|stdout|message|output|match|excinfo|body|error|detail|reason", re.IGNORECASE
)
PY_CHECKER_CALL = re.compile(r"assert|expect|refus|reject|deny|denied|fail", re.IGNORECASE)


def _is_nonzero_int(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Constant)
        and isinstance(node.value, int)
        and not isinstance(node.value, bool)
        and node.value != 0
    )


def _status_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Attribute) and node.attr in PY_STATUS_ATTRS:
        return node.attr
    if isinstance(node, ast.Name) and node.id in PY_STATUS_ATTRS:
        return node.id
    return None


HTTP_STATUS_ATTRS = {"status_code", "status"}
SUCCESS_NAME = re.compile(r"(?:^|_)(?:OK|SUCCESS|PASS|CLEAN|ZERO)(?:_|$)")


def _is_refusal_value(attr: str, node: ast.AST) -> bool:
    if attr in HTTP_STATUS_ATTRS:
        return isinstance(node, ast.Constant) and isinstance(node.value, int) and 400 <= node.value <= 599
    if isinstance(node, ast.Name | ast.Attribute):
        name = ast.unparse(node).split(".")[-1]
        return name.isupper() and not SUCCESS_NAME.search(name)
    if attr == "code" and _is_nonzero_int(node) and 100 <= node.value <= 999:
        return 400 <= node.value <= 599  # an HTTP status; a shorter `.code` is an exit code
    return _is_nonzero_int(node)


def _is_zero(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and node.value == 0


def _is_exit_name(node: ast.AST) -> bool:
    return _status_name(node) not in (None, *HTTP_STATUS_ATTRS)


def _py_status_assert(test: ast.AST) -> bool:
    if not isinstance(test, ast.Compare) or len(test.ops) != 1:
        return False
    return _py_status_compare(test.left, test.comparators[0], test.ops[0])


def _py_status_compare(left: ast.AST, right: ast.AST, op: ast.cmpop) -> bool:
    if isinstance(op, ast.Eq):
        if (attr := _status_name(left)) is not None and _is_refusal_value(attr, right):
            return True
        return (attr := _status_name(right)) is not None and _is_refusal_value(attr, left)
    if isinstance(op, ast.NotEq):
        return (_is_exit_name(left) and _is_zero(right)) or (_is_exit_name(right) and _is_zero(left))
    return False


# unittest.TestCase uses these operand names and a separate optional msg.
# Recognize only direct self calls; this is not general method resolution.
_PY_UNITTEST_ARGS = {
    "assertEqual": ("first", "second"),
    "assertNotEqual": ("first", "second"),
    "assertIn": ("member", "container"),
    "assertNotIn": ("member", "container"),
    "assertRegex": ("text", "expected_regex"),
    "assertNotRegex": ("text", "unexpected_regex"),
    "assertTrue": ("expr",),
    "assertFalse": ("expr",),
}


def _py_unittest_args(call: ast.Call) -> tuple[str, list[ast.AST]] | None:
    target = call.func
    if not (isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name)
            and target.value.id == "self" and target.attr in _PY_UNITTEST_ARGS):
        return None
    names = (*_PY_UNITTEST_ARGS[target.attr], "msg")
    if len(call.args) > len(names) or any(isinstance(arg, ast.Starred) for arg in call.args):
        return None
    bound = dict(zip(names, call.args))
    for kw in call.keywords:
        if kw.arg not in names or kw.arg in bound:
            return None
        bound[kw.arg] = kw.value
    if any(name not in bound for name in names[:-1]):
        return None
    return target.attr, [bound[name] for name in names[:-1]]


def _py_unittest_status(call: ast.Call) -> bool:
    parsed = _py_unittest_args(call)
    if parsed is None:
        return False
    method, args = parsed
    if method == "assertEqual":
        return _py_status_compare(*args, ast.Eq())
    if method == "assertNotEqual":
        return _py_status_compare(*args, ast.NotEq())
    return False


def _py_text_checked_below(func: ast.AST, line: int) -> bool:
    """Whether a check below `line` looks for given text, as in `"bad option" in captured.err`."""
    for node in ast.walk(func):
        if getattr(node, "lineno", 0) <= line:
            continue
        if isinstance(node, ast.Assert) and isinstance(test := node.test, ast.Compare):
            wanted = test.left if isinstance(test.ops[0], ast.In) else None
        elif isinstance(node, ast.Call) and (parsed := _py_unittest_args(node)) is not None:
            method, operands = parsed
            wanted = {"assertIn": operands[0], "assertRegex": operands[-1]}.get(method)
        else:
            continue
        if isinstance(wanted, ast.Constant) and isinstance(wanted.value, str | bytes):
            return True
    return False


def _py_detail_checked(func: ast.AST, *, unittest_status: bool = False) -> bool:
    for node in ast.walk(func):
        if isinstance(node, ast.Assert) and not _py_status_assert(node.test):
            test = node.test
            membership = isinstance(test, ast.Compare) and any(
                isinstance(o, ast.In | ast.NotIn) for o in test.ops
            )
            if PY_DETAIL_WORDS.search(ast.unparse(test)) or (
                membership and _status_name(test.left) is None and not _is_nonzero_int(test.left)
            ):
                return True
        if isinstance(node, ast.Call):
            name = ast.unparse(node.func)
            if unittest_status and (parsed := _py_unittest_args(node)) is not None:
                method, operands = parsed
                # A status comparison's diagnostic is only printed if the
                # assertion fails. It cannot distinguish which guard refused.
                if method in ("assertEqual", "assertNotEqual") and any(
                    _status_name(arg) is not None for arg in operands
                ):
                    continue
                if any(
                    isinstance(n, ast.Name | ast.Attribute)
                    and PY_DETAIL_WORDS.search(n.id if isinstance(n, ast.Name) else n.attr)
                    or isinstance(n, ast.Constant) and isinstance(n.value, str | bytes) and len(n.value) >= 6
                    for arg in operands for n in ast.walk(arg)
                ):
                    return True
                continue
            if "raises" in name and any(k.arg == "match" for k in node.keywords):
                return True
            if PY_CHECKER_CALL.search(name) and any(
                isinstance(n, ast.Constant) and isinstance(n.value, str | bytes) and len(n.value) >= 6
                for arg in [*node.args, *(k.value for k in node.keywords)]
                for n in ast.walk(arg)
            ):
                return True
    return False


def _expects_generic(node: ast.AST) -> bool:
    """A tuple of exception types is as weak as its most generic member."""
    if isinstance(node, ast.Tuple):
        return any(_expects_generic(item) for item in node.elts)
    return ast.unparse(node).split(".")[-1] in GENERIC_ERRORS


STMT_LIST_FIELDS = ("body", "orelse", "finalbody", "handlers", "cases")


def _functions(tree: ast.AST):
    """Yield every def in the tree. A def is a statement, so only statement lists are walked."""
    todo = [tree]
    while todo:
        node = todo.pop()
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            yield node
        for field in STMT_LIST_FIELDS:
            todo.extend(getattr(node, field, ()))


def scan_python(path: str, text: str) -> list[Hit]:
    tree = ast.parse(text)
    hits: list[Hit] = []
    for func in _functions(tree):
        if not func.name.startswith("test"):
            continue
        status_line = unittest_line = None
        for node in ast.walk(func):
            if isinstance(node, ast.Assert):
                if _py_status_assert(node.test) and status_line is None:
                    status_line = node.lineno
                t = node.test
                if isinstance(t, ast.BoolOp) and isinstance(t.op, ast.Or):
                    ins = [
                        v
                        for v in t.values
                        if isinstance(v, ast.Compare) and any(isinstance(o, ast.In) for o in v.ops)
                    ]
                    if len(ins) >= 2:
                        hits.append((path, node.lineno, "or-alternative", func.name, ast.unparse(t)[:140]))
            if (unittest_line is None and isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr in ("assertEqual", "assertNotEqual")
                    and _py_unittest_status(node)):
                unittest_line = node.lineno
            if isinstance(node, ast.With | ast.AsyncWith):
                for item in node.items:
                    call = item.context_expr
                    if (
                        isinstance(call, ast.Call)
                        and ast.unparse(call.func).endswith(("raises", "assertRaises"))
                        and not any(k.arg == "match" for k in call.keywords)
                        and call.args
                        and _expects_generic(call.args[0])
                    ):
                        var = item.optional_vars
                        # `var` may also be an attribute, as in `as self.cm`.
                        target = var and ast.unparse(var)
                        used = var is not None and any(
                            isinstance(n, type(var)) and isinstance(n.ctx, ast.Load) and ast.unparse(n) == target
                            for stmt in func.body
                            for n in ast.walk(stmt)
                            if stmt is not node
                        )
                        if not used and not _py_text_checked_below(func, node.end_lineno):
                            hits.append((path, node.lineno, "bare-throw", func.name, ast.unparse(call)[:140]))
            # raises(X, f) as a statement drops the exception, and its keywords go to f, match= included.
            if isinstance(node, ast.Expr) and isinstance(call := node.value, ast.Call):
                name = ast.unparse(call.func).split(".")[-1]
                if (name in ("raises", "assertRaises") and len(call.args) > 1 and _expects_generic(call.args[0])
                        and not _py_text_checked_below(func, node.end_lineno)):
                    hits.append((path, node.lineno, "bare-throw", func.name, ast.unparse(call)[:140]))
        if status_line is not None and not _py_detail_checked(func):
            hits.append(
                (path, status_line, "status-only", func.name, "status/exit code is the only refusal evidence")
            )
        elif status_line is None and unittest_line is not None and not _py_detail_checked(func, unittest_status=True):
            hits.append(
                (path, unittest_line, "status-only", func.name, "status/exit code is the only refusal evidence")
            )
    return hits


def _line_numbers(text: str, offsets: list[int]) -> list[int]:
    """1-based line of each ascending offset, counting only the text between neighbours."""
    lines, line, previous = [], 1, 0
    for offset in offsets:
        line += text.count("\n", previous, offset)
        previous = offset
        lines.append(line)
    return lines


def _blocks(text: str, start_re: re.Pattern[str]) -> list[tuple[int, str, str]]:
    starts = [(m.start(), m.group("name")) for m in start_re.finditer(text)]
    out = []
    lines = _line_numbers(text, [offset for offset, _ in starts])
    for i, (offset, name) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(text)
        out.append((lines[i], name, text[offset:end]))
    return out


JS_START = re.compile(
    r"\b(?:it|test)(?:\.(?:only|skip|todo|fails|failing|concurrent|sequential|(?:each|for)\([^)]*\)))*"
    r"\s*\(\s*(['\"`])(?P<name>.+?)\1"
)
JS_BARE_THROW = re.compile(r"(?<!\.not)\.(?:toThrow|toThrowError)\(\s*\)")
JS_STATUS = re.compile(
    r"expect\([^)]*\.(?:status|statusCode|exitCode|code)\)\s*\.(?:toBe|toEqual|toStrictEqual)\(\s*(?:[45]\d\d|[1-9]\d?)\s*\)"
    r"|toHaveProperty\(\s*['\"](?:status|statusCode)['\"]\s*,\s*[45]\d\d"
    r"|\.expect\(\s*[45]\d\d\s*\)(?!\s*\.\s*expect)"
    r"|toHaveStatus\(\s*[45]\d\d"
)
JS_DETAIL = re.compile(
    r"expect\([^)]*(?:body|message|error|text|json|data|detail|stderr|stdout|errors)\b"
    r"|\.(?:toThrow|toThrowError|rejects\.toThrow)\(\s*[^\s)]"
    r"|toMatchObject|toMatchInlineSnapshot|toMatchSnapshot|toContain\(|toMatch\("
    r"|toHaveBeenCalledWith\([^)]*['\"`]"
)
JS_OR = re.compile(r"expect\([^;]*\|\|[^;]*\)\s*\.(?:toBe\(\s*true|toBeTruthy)")


def scan_js(path: str, text: str) -> list[Hit]:
    hits: list[Hit] = []
    for line, name, body in _blocks(text, JS_START):
        if (m := JS_BARE_THROW.search(body)) and not JS_DETAIL.search(body):
            hits.append((path, line, "bare-throw", name, m.group(0)))
        if JS_STATUS.search(body) and not JS_DETAIL.search(body):
            hits.append((path, line, "status-only", name, JS_STATUS.search(body).group(0)[:140]))
        if m := JS_OR.search(body):
            hits.append((path, line, "or-alternative", name, m.group(0)[:140]))
    return hits


PHP_START = re.compile(
    r"function\s+(?P<name>test\w*)\s*\("
    r"|(?:#\[Test\]|@test)[\s\S]{0,200}?function\s+(?P<name2>\w+)\s*\("
    r"|^[^\S\n]*(?:it|test)\s*\(\s*(['\"])(?P<name3>.+?)\3",
    re.MULTILINE,
)
PHP_STATUS = re.compile(
    r"->assert(?:Status\(\s*[45]\d\d|Forbidden|Unauthorized|NotFound|Unprocessable|BadRequest|Conflict|ServerError|MethodNotAllowed)\b"
)
PHP_DETAIL = re.compile(
    r"assertJsonValidationErrors|assertInvalid|assertJsonPath|assertJsonFragment|assertJson\(|assertExactJson|assertSee"
    r"|assertSessionHasErrors|expectExceptionMessage|assertStringContainsString|assertJsonStructure|->json\(\s*['\"]"
)
PHP_EXPECT = re.compile(r"expectException\(\s*(?P<cls>[\w\\]+)::class")


def scan_php(path: str, text: str) -> list[Hit]:
    hits: list[Hit] = []
    starts = []
    for m in PHP_START.finditer(text):
        starts.append((m.start(), m.group("name") or m.group("name2") or m.group("name3")))
    lines = _line_numbers(text, [offset for offset, _ in starts])
    for i, (offset, name) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(text)
        body, line = text[offset:end], lines[i]
        if (m := PHP_STATUS.search(body)) and not PHP_DETAIL.search(body):
            hits.append((path, line, "status-only", name, m.group(0)))
        for m in PHP_EXPECT.finditer(body):
            if "expectExceptionMessage" not in body and m.group("cls").split("\\")[-1] in GENERIC_ERRORS:
                hits.append(
                    (path, line, "bare-throw", name, f"expectException({m.group('cls')}) without a message")
                )
                break
        for m in re.finditer(r"->(?:throws|toThrow)\(\s*(?P<cls>[\w\\]+)::class\s*\)", body):
            if m.group("cls").split("\\")[-1] in GENERIC_ERRORS:
                hits.append(
                    (path, line, "bare-throw", name, f"Pest throws({m.group('cls')}) without a message")
                )
                break
    return hits


# Heuristic subset of duplicate_tests.rust_tests. Allow two nested
# square-bracket levels in macro arguments (e.g. test_case(vec![vec![1]])),
# while retaining the simple form for unbalanced brackets in literal text.
# Commit to each complete attribute so repeated attributes cannot cause a
# combinatorial retry of the overlapping alternatives. Not a Rust tokenizer:
# deeper nesting, comments between attributes and other modifiers may be missed.
# Treat a complete char or raw string as a single atom, before its opening
# characters can be interpreted individually. Lifetimes still fall through
# to ordinary text. Each embedded raw-string pattern needs its own group name.
def _rs_atom(group: str) -> str:
    raw = rf'r(?P<{group}>#{{0,255}})"[\s\S]*?"(?P={group})'
    char = r"""'(?:\\(?:u\{[0-9a-fA-F_]+\}|x[0-9a-fA-F]{2}|[^\r\n])|[^'\\\r\n])'"""
    return rf'(?>{raw}|{char}|"(?:\\[\s\S]|[^"\\])*"|[^\[\]"])'


def _rs_nested(prefix: str) -> str:
    outer, inner, deepest = (_rs_atom(f"{prefix}{i}") for i in range(3))
    return rf"(?:{outer}|\[(?:{inner}|\[{deepest}*\])*\])*"


_RS_ATTR_CONTENT = rf"(?:{_rs_nested('attr')}|[^\]]*)"
RS_START = re.compile(
    rf"#\[(?:(?:\w+::)*(?:test|rstest|test_case)|quickcheck)(?>(?:\s*\((?:{_rs_nested('marker')}|[^\]]*)\))?\])"
    rf"(?P<attrs>(?:\s*#\[(?>{_RS_ATTR_CONTENT}\]))*)\s*"
    r"(?:pub(?:\s*\(\s*crate\s*\))?\s+)?(?:async\s+)?fn\s+(?P<name>\w+)"
)
RS_IS_ERR = re.compile(r"assert!\((?!\s*!)[^;]*?\.is_err\(\)\s*\)|(?<!!)\bmatches!\([^;]*Err\(\s*_\s*\)\s*\)")
RS_DETAIL = re.compile(
    r"unwrap_err\(\)|\.err\(\)|to_string\(\)|expect_err|Err\(\s*[A-Z]\w*(?:::\w+)+|contains\("
)

# An assertion's optional diagnostic message is only printed on failure; it
# does not constrain the error. Recognize a top-level comma after is_err(),
# not an argument inside another call. Reuse the attribute literal grammar,
# and skip comments (including Rust's nested block comments).
_RS_ASSERT_TOKEN = re.compile(
    rf"(?P<assert_open>\bassert\s*!\s*[(\[{{])|(?P<comment>//[^\n]*|/\*)"
    rf"|(?P<turbofish>::\s*<)|->|=>|(?P<punct>[()\[\]{{}},<>])|(?P<space>\s+)"
    rf"|{_rs_atom('assert_raw')}"
)
_RS_MESSAGE_SUFFIX = re.compile(r"\.is_err\s*\(\s*\)\s*$")
_RS_COMMENT_EDGE = re.compile(r"/\*|\*/")
_RS_CLOSERS = {"(": ")", "[": "]", "{": "}"}


def _rs_message_status(body: str) -> str | None:
    if not re.search(r"\.is_err\s*\(\s*\)\s*(?:,|/)", body):
        return None
    position = 0
    assertion = argument = end = None
    stack: list[str] = []
    while position < len(body):
        token = _RS_ASSERT_TOKEN.match(body, position)
        if token is None:
            position += 1
            continue
        position = token.end()
        if token.group("comment"):
            if token.group() == "/*":
                depth = 1
                while depth and (edge := _RS_COMMENT_EDGE.search(body, position)):
                    depth += 1 if edge.group() == "/*" else -1
                    position = edge.end()
                if depth:
                    break
            continue
        if token.group("space"):
            continue
        if token.group("assert_open"):
            if assertion is None:
                assertion, argument, end = token.start(), position, position
                stack.clear()
                continue
            stack.append(_RS_CLOSERS[token.group()[-1]])
        elif assertion is not None and token.group("turbofish"):
            stack.append(">")
        elif assertion is not None and (punct := token.group("punct")):
            if punct in _RS_CLOSERS:
                stack.append(_RS_CLOSERS[punct])
            elif punct == "<" and (stack and stack[-1] == ">" or end == argument):
                # Nested generic parameters or a leading qualified path;
                # ordinary comparison operators do not open delimiters.
                stack.append(">")
            elif stack and punct == stack[-1]:
                stack.pop()
            elif not stack and punct == "," and argument is not None:
                assert end is not None
                value = body[argument:end].strip()
                if not value.startswith("!") and _RS_MESSAGE_SUFFIX.search(value):
                    return body[assertion:position]
                # Keep skipping the macro until its closing delimiter; an
                # assertion in its failure-only message is not a test check.
                argument = None
            elif punct in (")", "]", "}") and not stack:
                assertion = None
        if assertion is not None:
            end = position
    return None


def scan_rust(path: str, text: str) -> list[Hit]:
    hits: list[Hit] = []
    starts = [(m.start(), m.group("name"), m.group("attrs")) for m in RS_START.finditer(text)]
    lines = _line_numbers(text, [offset for offset, _, _ in starts])
    # Source lines with their endings, split as str.splitlines() splits them, and
    # the offset just past each one, so attributes above a test are found
    # without re-splitting the text before every test.
    source_lines = text.splitlines(keepends=True)
    line_ends = list(accumulate(map(len, source_lines)))
    for i, (offset, name, attrs) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(text)
        body, line = text[offset:end], lines[i]
        # Attribute lines directly above the #[test] line, nearest first, walking
        # past lines with three or more leading slashes without matching
        # attributes inside the comment text.
        # Text before #[test] on its own line counts only if it is not just
        # indentation, so an indented test still reaches the lines above it.
        row = bisect_right(line_ends, offset)
        row_start = line_ends[row - 1] if row else 0
        above = [text[row_start:offset]] if text[row_start:offset].strip() else []
        leading = []
        for prior in chain(above, (source_lines[j] for j in range(row - 1, -1, -1))):
            stripped = prior.strip()
            if stripped.startswith("///"):
                continue
            if not stripped.startswith("#["):
                break
            leading.append(prior)
        if "#[should_panic]" in attrs or any("#[should_panic]" in p for p in leading):
            hits.append((path, line, "should-panic", name, "#[should_panic] without expected ="))
        m = RS_IS_ERR.search(body)
        status = m.group(0) if m else _rs_message_status(body)
        if status and not RS_DETAIL.search(body):
            hits.append((path, line, "status-only", name, status[:140]))
    return hits


SCANNERS = {
    ".py": scan_python,
    ".rs": scan_rust,
    ".php": scan_php,
    **{ext: scan_js for ext in (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".mts", ".cts")},
}


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("patterns", nargs="+", help="globs of test files (** allowed)")
    parser.add_argument("--kind", action="append", choices=KINDS, help="only report these kinds")
    args = parser.parse_args()

    pattern_files = [(pattern, expand([pattern])) for pattern in args.patterns]
    matched = sorted({name for _, names in pattern_files for name in names})
    unmatched = [pattern for pattern, names in pattern_files if not names]
    for pattern in unmatched:
        print(f"weak_negatives: unmatched pattern (no eligible files): {pattern}", file=sys.stderr)
    files = [name for name in matched if Path(name).suffix in SCANNERS]
    unsupported = [name for name in matched if Path(name).suffix not in SCANNERS]
    if not files:
        print("weak_negatives: no supported files matched; audit input is incomplete", file=sys.stderr)
        return 2
    for name in unsupported:
        print(f"weak_negatives: unsupported file: {name}", file=sys.stderr)
    hits: list[Hit] = []
    failures = 0
    for name in files:
        scanner = SCANNERS[Path(name).suffix]
        try:
            hits.extend(scanner(name, Path(name).read_text(errors="replace")))
        # ast.parse also raises ValueError (some f-strings on 3.12+), RecursionError and
        # MemoryError (expressions nested too deep); one such file must not end the scan.
        except (OSError, SyntaxError, ValueError, RecursionError, MemoryError) as error:
            failures += 1
            print(f"weak_negatives: unparsed {name}: {error}", file=sys.stderr)
    if args.kind:
        hits = [h for h in hits if h[2] in args.kind]
    for path, line, kind, test, detail in sorted(hits):
        print(f"{path}:{line}  [{kind}]  {test}  -- {detail}")
    counts = Counter(h[2] for h in hits)
    summary = ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "none"
    print(
        f"\n{len(files) - failures} supported files scanned; {failures} unparsed; "
        f"{len(unsupported)} unsupported; {len(unmatched)} unmatched patterns; "
        f"{len(hits)} candidates ({summary})",
        file=sys.stderr,
    )
    return 2 if failures or unsupported or unmatched else 0


if __name__ == "__main__":
    sys.exit(main())
