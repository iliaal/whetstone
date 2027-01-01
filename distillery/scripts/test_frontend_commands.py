import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest


ROOT = Path(__file__).resolve().parents[2]
COMMANDS = ROOT / "plugins/whetstone/commands"
PORT_HELPER = COMMANDS / "scripts/resolve-dev-port"
VIDEO_COMMAND = COMMANDS / "ia-feature-video.md"


def resolve_port(directory, *arguments):
    command = ["bash", str(PORT_HELPER), *arguments]
    result = subprocess.run(command, cwd=directory, capture_output=True, text=True, check=True)
    assert result.stderr == ""
    return result.stdout.strip()


@pytest.mark.parametrize(
    ("dependencies", "expected"),
    [
        ({"astro": "*"}, "4321"),
        ({"nuxt": "*"}, "3000"),
        ({"vite": "*"}, "5173"),
        ({"@sveltejs/kit": "*"}, "5173"),
        ({"next": "*"}, "3000"),
        ({"astro": "*", "vite": "*"}, "4321"),
        ({"nuxt": "*", "vite": "*"}, "3000"),
        ({}, "3000"),
    ],
)
def test_framework_port_defaults(tmp_path, dependencies, expected):
    (tmp_path / "package.json").write_text(json.dumps({"devDependencies": dependencies}))
    assert resolve_port(tmp_path) == expected


@pytest.mark.parametrize(("framework", "expected"), [("astro", "4321"), ("@sveltejs/kit", "5173")])
def test_framework_port_default_with_many_dependencies(tmp_path, framework, expected):
    dependencies = {framework: "*", **{f"package-{n}": "*" for n in range(30000)}}
    (tmp_path / "package.json").write_text(json.dumps({"dependencies": dependencies}))
    assert resolve_port(tmp_path) == expected


def test_explicit_and_configured_ports_override_framework_defaults(tmp_path):
    (tmp_path / "package.json").write_text(json.dumps({
        "devDependencies": {"astro": "*"},
        "scripts": {"dev": "astro dev --port 4567"},
    }))
    (tmp_path / ".env").write_text("PORT=6789\n")
    assert resolve_port(tmp_path, "01234") == "1234"
    assert resolve_port(tmp_path) == "4567"
    (tmp_path / "package.json").write_text(json.dumps({"devDependencies": {"astro": "*"}}))
    assert resolve_port(tmp_path) == "6789"


@pytest.mark.parametrize(
    ("value", "expected"),
    [("00001", "1"), ("00065535", "65535"), ("0", "3000"), ("65536", "3000"),
     ("18446744073709556789", "3000"), ("-5173", "3000")],
)
def test_port_is_bounded_before_arithmetic(tmp_path, value, expected):
    assert resolve_port(tmp_path, value) == expected
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"dev": f"vite -p {value}"}}))
    (tmp_path / ".env").write_text(f"PORT={value}\n")
    assert resolve_port(tmp_path) == expected
    (tmp_path / "package.json").unlink()
    assert resolve_port(tmp_path) == expected


@pytest.mark.parametrize("value", ["0", "65536"])
def test_nested_literal_out_of_range_uses_same_bounded_default(tmp_path, value):
    launcher = f"""concurrently "sh -c 'vite --port {value}'" "node api.js" """
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"dev": launcher}}))
    (tmp_path / ".env").write_text("PORT=6789\n")
    assert resolve_port(tmp_path) == "3000"


@pytest.mark.parametrize("reverse", [False, True])
def test_port_follows_the_selected_launcher(tmp_path, reverse):
    launchers = [("start", "vite preview -p 4299"), ("dev", "vite --port=4511")]
    if reverse:
        launchers.reverse()
    (tmp_path / "package.json").write_text(json.dumps({"scripts": dict(launchers)}))
    assert resolve_port(tmp_path) == "4511"
    assert resolve_port(tmp_path, "", "start") == "4299"
    assert resolve_port(tmp_path, "5500", "start") == "5500"


def test_port_uses_environment_when_selected_launcher_has_no_port(tmp_path):
    (tmp_path / "package.json").write_text(json.dumps({
        "scripts": {"start": "vite preview --port 4299", "dev": "vite"},
    }))
    (tmp_path / ".env").write_text("PORT=4511\n")
    assert resolve_port(tmp_path) == "4511"
    assert resolve_port(tmp_path, "", "dev") == "4511"


@pytest.mark.parametrize(
    "launcher",
    [
        "vite --port '04511'",
        'vite --port="04511"',
        'vite -p "04511" --host',
        "vite -p='04511'; echo done",
        "vite --port 4511 && echo done",
    ],
)
def test_port_accepts_literal_quoted_launcher_arguments(tmp_path, launcher):
    (tmp_path / "package.json").write_text(json.dumps({
        "scripts": {"dev": launcher, "start": "vite --port 4822"},
    }))
    (tmp_path / ".env").write_text("PORT=6789\n")
    assert resolve_port(tmp_path) == "4511"
    assert resolve_port(tmp_path, "", "dev") == "4511"
    assert resolve_port(tmp_path, "", "start") == "4822"


@pytest.mark.parametrize(
    "launcher",
    [
        """concurrently "sh -c 'vite --port 4511'" "node api.js" """,
        """concurrently 'sh -c "vite --port 4511"' 'node api.js'""",
        r'concurrently "sh -c \"vite --port 4511\"" "node api.js"',
        r'sh -c "sh -c \"sh -c \\\"vite --port 4511\\\"\""',
        """concurrently "sh -c 'vite --port=04511' --flag" "node api.js" """,
        """concurrently "sh -c 'vite -p 4511'; echo done" "node api.js" """,
        """concurrently "sh -c 'vite --port 4511'" "vite --port 4822" """,
        'concurrently "vite --port 4511" "node api.js"',
        "concurrently 'vite --port 4511' 'node api.js'",
        'sh -c "vite --port=04511"',
        "bash -c 'vite -p 04511'; echo done",
        'concurrently "vite --port 4511" "vite --port 4822"',
        """concurrently "vite --port '04511'" "node api.js" """,
        """concurrently 'vite --port "04511"' 'node api.js'""",
        'concurrently "vite --port 4511 --host" "node api.js"',
        'echo "\\""; concurrently "vite --port 4511" "node api.js"',
        'echo \'literal double quote: "\'; concurrently \'vite --port 4511\' \'node api.js\'',
    ],
)
def test_port_accepts_literal_at_end_of_quoted_command(tmp_path, launcher):
    (tmp_path / "package.json").write_text(json.dumps({
        "scripts": {"dev": launcher, "start": "vite --port 4822"},
        "devDependencies": {"vite": "*"},
    }))
    (tmp_path / ".env").write_text("PORT=6789\n")
    assert resolve_port(tmp_path) == "4511"
    assert resolve_port(tmp_path, "", "dev") == "4511"
    assert resolve_port(tmp_path, "", "start") == "4822"


@pytest.mark.parametrize(
    "launcher",
    [
        """concurrently "vite --port 4511' x'" "node api.js" """,
        """concurrently "sh -c 'vite --port 4511'abc" "node api.js" """,
        """concurrently "sh -c 'vite --port 4511'"x "node api.js" """,
        """concurrently "sh -c 'vite --port 4511''" "node api.js" """,
        """concurrently "sh -c 'vite --port 4511'""",
        """concurrently "sh -c 'vite --port 4511'"' "node api.js" """,
        """concurrently "sh -c 'vite --port 4511' --flag""",
        'concurrently "vite --port 4511abc" "node api.js"',
        'concurrently "vite --port 4511.5" "node api.js"',
        'vite --port 4511"x"',
        'vite --port 4511" x"',
        "vite --port 4511' x'",
        'vite --port 4511"',
        'vite --port="4511"x',
        "vite --port '4511'x",
    ],
)
def test_port_rejects_partial_value_next_to_quote(tmp_path, launcher):
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"dev": launcher}}))
    (tmp_path / ".env").write_text("PORT=6789\n")
    assert resolve_port(tmp_path) == "6789"


def test_port_skips_invalid_quote_boundary_before_later_valid_argument(tmp_path):
    launcher = 'vite --port 4511" x" --port 4822'
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"dev": launcher}}))
    assert resolve_port(tmp_path) == "4822"


def test_port_skips_invalid_nested_quote_before_later_valid_argument(tmp_path):
    launcher = """concurrently "sh -c 'vite --port 4511'abc" "vite --port 4822" """
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"dev": launcher}}))
    assert resolve_port(tmp_path) == "4822"


def test_nested_launcher_is_read_as_data(tmp_path):
    launcher = """concurrently "sh -c 'touch should-not-exist; vite --port 4511'" """
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"dev": launcher}}))
    assert resolve_port(tmp_path) == "4511"
    assert not (tmp_path / "should-not-exist").exists()


@pytest.mark.parametrize(
    "assignment",
    [
        "PORT='04511'\n",
        "  export PORT = '04511' # comment\r\n",
        'PORT="04511" # comment\n',
        "PORT=04511 # comment\n",
    ],
)
def test_port_accepts_literal_quoted_env_values(tmp_path, assignment):
    (tmp_path / ".env.development.local").write_bytes(assignment.encode())
    (tmp_path / ".env").write_text("PORT=6789\n")
    assert resolve_port(tmp_path) == "4511"


@pytest.mark.parametrize(
    "launcher",
    ["vite --port 4511abc", 'vite --port="4511"x', "vite -p '4511x'"],
)
def test_port_does_not_accept_partial_launcher_values(tmp_path, launcher):
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"dev": launcher}}))
    (tmp_path / ".env").write_text("PORT=6789\n")
    assert resolve_port(tmp_path) == "6789"


@pytest.mark.parametrize(
    "assignment",
    ['PORT=4511abc', 'PORT="4511', 'PORT=\'4511"', 'PORT="4511"extra'],
)
def test_port_does_not_accept_partial_env_values(tmp_path, assignment):
    (tmp_path / ".env.development.local").write_text(assignment + "\nPORT=4321\n")
    (tmp_path / ".env").write_text("PORT=6789\n")
    assert resolve_port(tmp_path) == "4321"


def test_first_env_port_is_not_lost_with_many_later_matches(tmp_path):
    (tmp_path / ".env.development.local").write_text(
        '# generated settings\n  export PORT = "03456" # first\n'
        + "PORT=9999\n" * 4096
    )
    (tmp_path / ".env").write_text("PORT=8888\n")

    assert resolve_port(tmp_path) == "3456"


def test_video_port_lookup_supports_plugin_paths_with_spaces(tmp_path):
    plugin_root = tmp_path / "plugin with spaces"
    target = plugin_root / "commands/scripts/resolve-dev-port"
    target.parent.mkdir(parents=True)
    shutil.copyfile(PORT_HELPER, target)
    (tmp_path / "package.json").write_text(json.dumps({"devDependencies": {"astro": "*"}}))
    invocation = next(
        line.strip() for line in VIDEO_COMMAND.read_text().splitlines()
        if "echo" in line and "commands/scripts/resolve-dev-port" in line
    )
    result = subprocess.run(
        ["bash", "-c", invocation], cwd=tmp_path, capture_output=True, text=True,
        env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(plugin_root)},
    )
    assert result.returncode == 0
    assert result.stderr == ""
    assert result.stdout.strip() == "http://localhost:4321"


def public_url_gate():
    match = re.search(r'^PREVIEW_URL=.*?\n(.*?)\n```', VIDEO_COMMAND.read_text(), re.M | re.S)
    assert match is not None
    return match.group(1)


def run_public_url_gate(video_url, preview_url, proxy=None):
    env = {key: value for key, value in os.environ.items() if not key.lower().endswith("_proxy")}
    env.update(VIDEO_URL=video_url, PREVIEW_URL=preview_url, NO_PROXY="*")
    if proxy:
        env.update(HTTPS_PROXY=proxy, NO_PROXY="")
    return subprocess.run(
        ["bash", "-c", public_url_gate()], env=env, capture_output=True, text=True, timeout=10,
    )


@pytest.mark.parametrize(
    ("video_status", "preview_status", "accepted", "requests_expected"),
    [
        (200, 200, True, ["/video", "/preview"]),
        (404, 200, False, ["/video"]),
        (200, 404, False, ["/video", "/preview"]),
        (302, 200, False, ["/video"]),
        (200, 302, False, ["/video", "/preview"]),
    ],
)
def test_video_requires_direct_success_for_both_urls(
    video_status, preview_status, accepted, requests_expected,
):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_HEAD(self):
            requests.append(self.path)
            self.send_response({"/video": video_status, "/preview": preview_status}[self.path])
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        result = run_public_url_gate(f"{base}/video", f"{base}/preview")
        assert (result.returncode == 0) is accepted, result.stderr
        assert requests == requests_expected
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    assert not thread.is_alive()


def test_proxy_connect_success_does_not_hide_tls_failure():
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    listener.settimeout(0.1)
    proxy = f"http://127.0.0.1:{listener.getsockname()[1]}"
    requests = []
    stopped = threading.Event()

    def answer_connect():
        try:
            while not stopped.is_set():
                try:
                    conn, _ = listener.accept()
                except TimeoutError:
                    continue
                with conn:
                    requests.append(conn.recv(8192))
                    conn.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
        finally:
            listener.close()

    thread = threading.Thread(target=answer_connect)
    thread.start()
    try:
        result = run_public_url_gate(
            "https://unreachable.invalid/video", "https://unreachable.invalid/preview", proxy,
        )
    finally:
        stopped.set()
        thread.join(timeout=2)
    assert not thread.is_alive()
    assert len(requests) == 1
    assert requests[0].startswith(b"CONNECT unreachable.invalid:443 ")
    assert result.returncode != 0
    assert "curl:" in result.stderr


def video_bash_block(heading):
    section = VIDEO_COMMAND.read_text().split(heading, 1)[1]
    return section.split("```bash\n", 1)[1].split("\n```", 1)[0]


@pytest.mark.parametrize("mktemp_fails", [False, True])
def test_video_capture_directory_is_required(tmp_path, mktemp_fails):
    repo_dir = tmp_path / "repo"
    external_tmp = tmp_path / "ext-tmp"
    home_dir = tmp_path / "home"
    repo_dir.mkdir()
    external_tmp.mkdir()
    home_dir.mkdir()
    git_env = {
        **os.environ,
        "HOME": str(home_dir),
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
    }
    subprocess.run(["git", "init", "-q", str(repo_dir)], check=True, env=git_env)
    source = video_bash_block("**Create an invocation-owned capture directory outside the repository:**")
    if mktemp_fails:
        source = r"""mktemp() { return 17; }
mkdir() { printf '%s\n' "$*" >> mkdir-calls; }
""" + source
    result = subprocess.run(
        ["bash", "-c", source], cwd=repo_dir, capture_output=True, text=True,
        env={**git_env, "TMPDIR": str(external_tmp)},
    )
    if mktemp_fails:
        assert result.returncode == 17
        assert not result.stdout
        assert not (repo_dir / "mkdir-calls").exists()
    else:
        assert result.returncode == 0, result.stderr
        capture = Path(result.stdout.strip())
        assert capture.is_absolute()
        assert capture.parent == external_tmp.resolve()
        assert not (repo_dir / "tmp").exists()
        assert {entry.name for entry in capture.iterdir() if entry.is_dir()} == {"videos", "screenshots"}


@pytest.mark.parametrize("tmpdir_rel", ["tmp", "."])
def test_video_capture_directory_escapes_tmpdir_inside_repo(tmp_path, tmpdir_rel):
    repo_dir = tmp_path / "repo"
    nested_dir = repo_dir / "nested"
    in_repo_tmp = repo_dir if tmpdir_rel == "." else repo_dir / tmpdir_rel
    home_dir = tmp_path / "home"
    fallback_tmp = tmp_path / "fallback-tmp"
    mktemp_args = tmp_path / "mktemp-args"
    nested_dir.mkdir(parents=True)
    in_repo_tmp.mkdir(parents=True, exist_ok=True)
    home_dir.mkdir()
    fallback_tmp.mkdir()
    git_env = {
        **os.environ,
        "HOME": str(home_dir),
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
    }
    subprocess.run(["git", "init", "-q", str(repo_dir)], check=True, env=git_env)
    redirect_mktemp = r"""mktemp() {
  printf '%s\n' "$*" >> "$MKTEMP_ARGS"
  if [ "$1" = "-d" ]; then
    case "$2" in
      /tmp/*) command mktemp -d "$FALLBACK_TMP/${2#/tmp/}" ;;
      "$TEST_ROOT"/*) command mktemp -d "$2" ;;
      *) printf 'unexpected mktemp template outside tmp_path: %s\n' "$2" >&2; return 99 ;;
    esac
  else
    printf 'unexpected mktemp invocation: %s\n' "$*" >&2
    return 99
  fi
}
"""
    source = redirect_mktemp + video_bash_block("**Create an invocation-owned capture directory outside the repository:**")
    result = subprocess.run(
        ["bash", "-c", source], cwd=nested_dir, capture_output=True, text=True,
        env={
            **git_env,
            "TMPDIR": str(in_repo_tmp),
            "FALLBACK_TMP": str(fallback_tmp),
            "TEST_ROOT": str(tmp_path.resolve()),
            "MKTEMP_ARGS": str(mktemp_args),
        },
    )
    assert result.returncode == 0, result.stderr
    assert mktemp_args.read_text().splitlines() == ["-d /tmp/feature-video.XXXXXXXX"]
    capture = Path(result.stdout.strip())
    assert capture.is_absolute()
    assert capture.parent == fallback_tmp.resolve()
    assert not capture.is_relative_to(repo_dir.resolve())
    assert not any(entry.name.startswith("feature-video.") for entry in in_repo_tmp.iterdir())
    assert {entry.name for entry in capture.iterdir() if entry.is_dir()} == {"videos", "screenshots"}


@pytest.mark.parametrize(
    ("failed_step", "expected_calls"),
    [
        ("open", ["open"]),
        ("wait", ["open", "wait"]),
        ("none", ["open", "wait", "screenshot"]),
    ],
)
def test_video_capture_requires_navigation_and_readiness(tmp_path, failed_step, expected_calls):
    mock = r"""agent-browser() {
  shift 2
  printf '%s\n' "$1" >> browser-calls
  [ "$1" != "$FAILED_STEP" ]
}
"""
    source = mock + video_bash_block("**Step 1: Navigate to starting point**")
    result = subprocess.run(
        ["bash", "-c", source], cwd=tmp_path, env={**os.environ, "FAILED_STEP": failed_step},
        capture_output=True, text=True,
    )
    assert (result.returncode == 0) is (failed_step == "none")
    assert (tmp_path / "browser-calls").read_text().splitlines() == expected_calls
