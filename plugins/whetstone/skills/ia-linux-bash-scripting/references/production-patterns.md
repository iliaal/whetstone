# Production patterns

## Production Patterns

**Dependency check:**
```bash
require() { command -v "$1" &>/dev/null || { printf 'Missing: %s\n' "$1" >&2; exit 1; }; }
require jq; require curl
```

**Dry-run wrapper:**
```bash
run() { if [[ "${DRY_RUN:-}" == "1" ]]; then printf '[dry] %s\n' "$*" >&2; else "$@"; fi; }
run cp "$src" "$dst"
```

**Atomic file write**: resolve symlinks before staging beside the destination. Preserve owner, group, and mode. Rename replaces only one directory entry. If aliases must stay linked, serialize writers and link changes under one lock. Check an existing target's device, inode, and link count (`stat -c '%d:%i:%h' -- "$target"`) before staging and immediately before rename. Abort on failure, changed values, or multiple links. Use this helper only where replacing one name suffices.
```bash
atomic_write() {
    local target=$1 tmp rc=0
    shift
    target=$(readlink -f -- "${target}") || return
    tmp=$(mktemp -- "${target}.tmp.XXXXXXXX") || return
    "$@" >"${tmp}" || rc=$?
    if ((rc == 0)) && [[ -e "${target}" ]]; then
        chown --reference="${target}" -- "${tmp}" &&
            chmod --reference="${target}" -- "${tmp}" || rc=$?
    fi
    if ((rc == 0)); then
        mv -fT -- "${tmp}" "${target}" || rc=$?
    fi
    rm -f -- "${tmp}"
    return "${rc}"
}
atomic_write /etc/app/config.yml generate_config
```

Keep new files at `mktemp`'s private mode (`0600` under a normal umask). Apply ownership before mode because changing ownership can clear special mode bits. If metadata cannot be preserved, return failure without replacing the destination. Use this helper for regular files in trusted directories with serialized writers; preserve ACLs or extended attributes separately when required.

The producer must return nonzero on generation failure; explicitly propagate failures inside shell functions because Bash suppresses `errexit` in this conditional context. Pipeline producers must enable `pipefail`. Do not pipe into this helper: an upstream failure cannot prevent a rename that already happened.

**Atomic multi-file activation**: N individually atomic copies are not an atomic interface: a failure after replacing the second of three leaves the old entry point running against a mixed set. Stage the release into a fresh uniquely-named directory, then swap one relative `current` symlink (`ln -sfn` onto a temp name, then `mv -T` it into place). A component that cannot join the swap (a separately installed helper that an already-running caller invokes) is installed *first*, so an interrupted run lands on old-caller/new-helper, and the helper's interface stays backward compatible. The failure fixture seeds a complete prior release, fails after one new component is staged, and asserts every prior component is still active.

**Retry with backoff:**
```bash
retry() { local n=0 max=5 delay=1; until "$@"; do ((++n>=max)) && return 1; sleep $delay; ((delay*=2)); done; }
retry curl -fsSL --connect-timeout 30 --max-time 300 "$url"
```

Bound every network call inside `retry`: without `--connect-timeout` and `--max-time`, curl on a stalled connection never exits, so `retry` never receives a status to act on.

**Choose ownership before locking.** Identify the invariant that requires concurrent writers to share one mutable object. For independent facts, consider one file per owner and combine records when reading, provided mixed generations are acceptable. For coupled decisions, serialize the whole check-and-update operation through a lock, transaction, or single writer. For a consistent multi-file view, coordinate readers with writers or pin one immutable published generation for the entire read. A single writer and individually atomic replacements do not by themselves provide an atomic snapshot across files.

**Script locking**: when concurrent runs must be serialized:
```bash
exec 9>/var/lock/"${0##*/}".lock
flock -n 9 || { printf 'Already running\n' >&2; exit 1; }
```

**Check, start, and verify a singleton daemon under the same lock.** Two callers that both pass a `pgrep` check can each start a server. One can unlink the other's socket and then exit. Launch the daemon with `9>&-` so it does not inherit the lock, and require a successful readiness probe on both the existing-process and startup paths:
```bash
ensure_mydaemon() (
  local sock=$1 lockfile=$2 status=0
  exec 9>"${lockfile}" || exit
  flock 9 || exit
  pgrep -x mydaemon >/dev/null || status=$?
  if ((status == 1)); then
    mydaemon --socket "${sock}" 9>&- &
  elif ((status != 0)); then
    exit "${status}"
  fi

  for _ in {1..50}; do
    if timeout --kill-after=0.1s 0.1s mydaemonctl --socket "${sock}" ping 9>&- >/dev/null 2>&1; then
      exit 0
    fi
    sleep 0.1
  done
  printf 'mydaemon did not become ready on %s\n' "${sock}" >&2
  exit 1
)
ensure_mydaemon /run/mydaemon.sock /var/lock/mydaemon.lock
```
Use the daemon's functional probe on the expected endpoint. Checking that the socket file exists accepts stale paths. Bound each attempt and return a failure when the readiness budget expires. In `pgrep … || mydaemon … &`, `&` backgrounds the whole list and the subshell can keep fd 9 open until the daemon exits.

**Idempotent operations.** Compare existing link text byte for byte. The sentinel preserves trailing newlines through command substitution. `ln -sT` treats an existing directory as a conflict.
```bash
ensure_dir()  { [[ -d "$1" ]] || mkdir -p -- "$1"; }
ensure_link() {
    local existing
    [[ -L "$2" ]] || { ln -sT -- "$1" "$2"; return; }
    existing=$(readlink -n -- "$2" && printf .) || return
    [[ "${existing%.}" == "$1" ]]
}
```

A linear script with irreversible steps (commit, push, tag, publish) must be re-runnable from any failure point, not just idempotent per primitive: make each step check-and-skip (`release_exists "$tag" || create_release "$tag"`) so a failure at step 4 is repaired by one re-invocation instead of a hand-reconstruction of steps 4-6.

**Input validation:** `[[ "$1" =~ ^[1-9][0-9]*$ ]] || die "Invalid: $1"`. Validate at script boundaries with `[[ =~ ]]`. The leading `[1-9]` also excludes zero-padded input, which arithmetic would read as octal; widening this to `^[0-9]+$` to admit `0` reintroduces that trap unless the value goes through `10#`

- `umask 077` for scripts creating sensitive files
- Distinguish syscall modes from utility options: umask masks a `mkdir(2)` mode, but GNU `mkdir -m 755` explicitly sets the resulting directory to `0755` even under `umask 077`. For a mode-preservation test, set the fixture's mode explicitly and assert the observed result; do not loosen the service's umask.
- Staging a file across users through a world-writable directory fails on the rename, not the read: `/tmp`'s sticky bit lets only the file's owner rename or unlink it, so a second user's `mv /tmp/f "$dest"` fails with `Operation not permitted` while `cp` succeeds. Copy as the destination user (`sudo -u <dest> cp -- /tmp/f "$target"`), then remove the staging copy as its creator
- Moving a secret out of argv into a temp file closes the `ps` / `/proc/<pid>/cmdline` exposure and nothing else. Bash stores a multi-line command as **one** history entry, heredoc body included, and the single-line form `printf %s '<value>' >"$tmp"` puts the value on the command line too. Take it from stdin and let a JSON-aware writer escape it:
  ```bash
  umask 077; tmp=$(mktemp); trap 'rm -f -- "$tmp"' EXIT
  IFS= read -rs SECRET                              # stdin: never a command line, never in history
  printf '%s' "$SECRET" | jq -Rs '{Password:.}' >"$tmp"
  ```
  Bash's builtin `printf` sends the value through stdin, avoiding `jq --arg`'s process-argument exposure; `jq -Rs` escapes JSON characters. Use `mktemp` rather than a predictable path that an attacker can replace with a symlink.
- Generate secret/token files with no trailing newline. `cmd >"$f"` keeps the `\n`, `$(cat "$f")` strips it, and CLI arguments of the `file://$f` shape transmit it verbatim, so one generated value installed into two consumers differs by one byte while both sides *display* the same characters and every constant-time comparison on the far side just returns false. Capture and check the generator before opening the output file: `token=$(cmd) || exit "$?"; printf '%s' "${token}" >"${f}"`. Verify with `wc -c < "$f"`
- Signal cleanup: use `trap 'cleanup; exit 130' INT` and `trap 'cleanup; exit 143' TERM` to report the conventional signal-specific exit status.
- Background fan-out: bare `wait` returns 0 even when a job failed, and `set -e` never sees a background job's status. Record each `$!` in an array, collect with `status=0; for pid in "${pids[@]}"; do wait "$pid" || status=$?; done`, and `exit "$status"`. A signal that ends the script does not stop its children, so have the EXIT trap send `kill -TERM` to each tracked PID that is still alive (`kill -0`) and `wait` for it. Signals reach only the tracked PIDs, not grandchildren those jobs started; use a process group (`setsid`) when the whole tree must stop.
- A script that shells out to a coding-agent or automation CLI with a prompt or task file whose content the script's author does not fully control (a ticket body, a generated plan, a file from another repo) must default to that CLI's most restrictive approval and execution mode. Never hardcode a full-auto or bypass flag. The task content is an indirect prompt-injection surface, so the execution mode is the last boundary the script can still enforce. Where an operator override is supported, validate the value against an explicit allowlist and reject anything unrecognized instead of passing it through:
  ```bash
  mode=${AGENT_MODE:-read-only}
  case $mode in
      read-only|ask) ;;
      *) die "Unsupported AGENT_MODE: $mode" ;;
  esac
  agent_cli --approval-mode "$mode" --task-file "$task"
  ```
  The allowlist deliberately omits the CLI's unattended mode; adding it is a reviewed change to the script, not an environment variable.

## Logging

```bash
log() { printf '[%s] [%s] %s\n' "$(date -Iseconds)" "$1" "${*:2}" >&2; }
info()  { log INFO "$@"; }
warn()  { log WARN "$@"; }
error() { log ERROR "$@"; }
die()   { error "$@"; exit 1; }
```

## Anti-Patterns

| Bad | Fix |
|-----|-----|
| `for f in $(ls)` | `for f in *; do` or `find -print0 \| while read` |
| `local x=$(cmd)` | `local x; x=$(cmd)` preserves exit code |
| `x=$(cmd)` then an `[[ -z $x ]]` fallback check | Capture status explicitly: `rc=0; x=$(cmd) \|\| rc=$?`. Accept output or fall back only for documented expected statuses; propagate operational failures. Handle partial output according to the command's status contract. |
| `x=$(cmd 2>/dev/null \|\| echo MISSING)` | Capture and test separately. A tool that prints to stdout *and* exits nonzero (some echo their unresolved argument before failing) contributes both strings, so `x` becomes `<junk>` + `MISSING` and every comparison built on it reports a spurious difference. The `2>/dev/null` that quiets the loop is also what hides the error line |
| `echo "$data"` | `printf '%s\n' "$data"` |
| `cat file \| grep` | `grep pat file` |
| `kill -9 $pid` first | `kill "$pid"` first, `-9` as last resort |
| `cd dir; cmd` | `cd dir || exit 1` or subshell `(cd dir && cmd)` |
| A multi-command shell block embedded in YAML or a `RUN` line | Select Bash explicitly before using `set -Eeuo pipefail`; these options are not portable to `sh`. Match the production interpreter and flags in tests. Capture failures before a trailing successful command can hide them, and keep intentional fallbacks explicit. |

For a workflow shell test, parse the actual YAML and require exactly one matching step ID in the target job. Run its `run` block in isolation with the configured shell and flags. Use temporary `PATH` stubs to record argument boundaries and simulate success and failure. Assert the exact argv, exit status, and outputs. Verify expression expansion and runner integration separately on the runner.
