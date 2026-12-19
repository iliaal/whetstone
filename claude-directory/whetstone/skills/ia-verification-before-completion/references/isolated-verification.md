# Isolated Verification

A green build or test run in the working tree is not proof the change is sound. Unrelated work-in-progress already present (uncommitted edits, untracked files, a sibling branch's leftovers) can supply a missing symbol, satisfy an import, or mask a break that the change alone would expose. The contaminated local pass is not the evidence; a clean pass in isolation is.

When the change is high-stakes (touches shared modules consumed elsewhere) or the tree cannot be made clean first, reproduce the pass against an explicit known-good base with only the selected owned delta applied.

1. Resolve the base and enumerate exact repository-relative file paths, including deleted paths, both sides of renames, and selected untracked files. Do not use directory or glob selections.
2. Choose the snapshot source. Leave `owned_patch` empty only when every base-to-current difference in each selected file is owned; this mode captures current bytes, including committed, staged, unstaged, and selected untracked work. It does not verify a staged-only or PR-head scope.
3. For mixed owned/caller hunks or another selected revision, prepare an owned-only checkout at the base, apply the inspected owned hunks there, and copy only the selected new-file bytes. Prefix each enumerated path with `:(top,literal)`. Stage the explicit files with `git add -- <pathspecs>` in that scratch checkout and export its reviewed binary `git diff --cached --no-textconv --no-ext-diff --binary --src-prefix=a/ --dst-prefix=b/ <base> -- <pathspecs>` to a private patch file. Clear any inherited `GIT_*PATHSPECS` overrides for those commands as in the recipe below. Set `owned_patch` to that absolute path. Inspect the patch against the requested scope before using it; a whole-file diff from the dirty caller is not an owned patch.
4. Materialize the snapshot using a separate index and a detached worktree. Check the expected tree and actual file content before running verification. Neither snapshot mode writes the caller's files or index.

This recipe requires Git, Bash, and Python 3. Fill the base, exact paths, optional reviewed patch, and build/test commands before running. Run it as its own process (the `bash <<'EOF'` wrapper below, or a script file): a shell tool may evaluate pasted command text where `set -e` is ignored, so a failed tree or content check would still reach the build and report a pass.

```bash
bash <<'EOF'
set -euo pipefail
umask 077
repo_root=$(git rev-parse --show-toplevel)
source_git_dir=$(git rev-parse --absolute-git-dir)
source_common_dir=$(git rev-parse --path-format=absolute --git-common-dir)
unset GIT_DIR GIT_WORK_TREE GIT_COMMON_DIR GIT_INDEX_FILE GIT_IMPLICIT_WORK_TREE GIT_PREFIX
unset GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_SHALLOW_FILE GIT_GRAFT_FILE
if [[ $(git -C "$repo_root" rev-parse --absolute-git-dir) != "$source_git_dir" ||
    $(git -C "$repo_root" rev-parse --path-format=absolute --git-common-dir) != "$source_common_dir" ]]; then
    printf 'Source checkout depends on inherited Git identity settings: %s\n' "$repo_root" >&2
    exit 1
fi
verify_base=$(git -C "$repo_root" rev-parse --verify "<known-good-commit>^{commit}")
owned_paths=(path/to/owned-file path/to/other-owned-file path/to/selected-new-file)
owned_pathspecs=()
for path in "${owned_paths[@]}"; do
    owned_pathspecs+=(":(top,literal)$path")
done
owned_patch=""
scratch_root=$(mktemp -d)
verify_dir="$scratch_root/tree"
snapshot_index="$scratch_root/index"
checkout_state=absent

cleanup() {
    local result=$? cleanup_status=0
    if [[ $checkout_state == ready ]]; then
        git -C "$repo_root" worktree remove --force "$verify_dir" || cleanup_status=$?
    elif [[ $checkout_state == creating ]]; then
        cleanup_status=1
    fi
    if ((cleanup_status == 0)); then
        rm -rf -- "$scratch_root" || cleanup_status=$?
    fi
    if ((cleanup_status != 0)); then
        printf 'Verification exit %d, cleanup incomplete (%d). Inspect %s\n' \
            "$result" "$cleanup_status" "$scratch_root" >&2
        ((result != 0)) || result=$cleanup_status
    fi
    exit "$result"
}
trap cleanup EXIT
snapshot_git() {
    GIT_INDEX_FILE="$snapshot_index" env -u GIT_LITERAL_PATHSPECS -u GIT_GLOB_PATHSPECS \
        -u GIT_NOGLOB_PATHSPECS -u GIT_ICASE_PATHSPECS git -C "$repo_root" "$@"
}

snapshot_git read-tree "$verify_base"
if [[ -n "$owned_patch" ]]; then
    snapshot_git apply --cached "$owned_patch"
else
    snapshot_git add --all --force -- "${owned_pathspecs[@]}"
fi
expected_tree=$(snapshot_git write-tree)
snapshot_git diff --cached --no-textconv --no-ext-diff --binary --src-prefix=a/ --dst-prefix=b/ "$verify_base" -- "${owned_pathspecs[@]}" > "$scratch_root/owned.patch"

checkout_state=creating
git -C "$repo_root" worktree add --detach "$verify_dir" "$verify_base"
checkout_state=ready
if [[ -s "$scratch_root/owned.patch" ]]; then
    git -C "$verify_dir" apply --index "$scratch_root/owned.patch"
fi
test "$(git -C "$verify_dir" write-tree)" = "$expected_tree"
git -C "$verify_dir" diff --quiet --no-textconv --no-ext-diff

python3 - "$repo_root" "$verify_dir" "$expected_tree" "$owned_patch" "${owned_paths[@]}" <<'PY'
import os
import pathlib
import stat
import subprocess
import sys

repo, target, tree, patch, *paths = sys.argv[1:]
pathspec_env = os.environ.copy()
for key in ("GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS"):
    pathspec_env.pop(key, None)

def actual(root, relative):
    path = pathlib.Path(root, relative)
    if path.is_symlink():
        return ("120000", os.fsencode(os.readlink(path)))
    if not path.exists():
        return None
    if not path.is_file():
        raise SystemExit(f"Expected a file path, not a directory: {relative}")
    mode = "100755" if path.stat().st_mode & stat.S_IXUSR else "100644"
    return (mode, path.read_bytes())

for relative in paths:
    parsed = pathlib.PurePosixPath(relative)
    if parsed.is_absolute() or ".." in parsed.parts or relative in ("", "."):
        raise SystemExit(f"Invalid repository-relative file path: {relative}")
    entry = subprocess.check_output(
        ["git", "-C", repo, "ls-tree", "-z", tree, "--", f":(top,literal){relative}"],
        env=pathspec_env,
    )
    if entry:
        metadata, recorded_path = entry.rstrip(b"\0").split(b"\t", 1)
        mode, kind, oid = metadata.split()
        if kind != b"blob" or recorded_path != os.fsencode(relative):
            raise SystemExit(f"Expected one exact blob path: {relative}")
        content = subprocess.check_output(["git", "-C", repo, "cat-file", "blob", oid.decode()])
        expected = (mode.decode(), content)
    else:
        expected = None
    if actual(target, relative) != expected:
        raise SystemExit(f"Materialized content/type/mode mismatch: {relative}")
    if not patch and actual(repo, relative) != expected:
        raise SystemExit(f"Caller bytes changed or Git conversion altered the snapshot: {relative}")
print(f"Verified actual content, type, and executable mode for {len(paths)} selected paths.")
PY

( cd "$verify_dir" && <build-command> && <test-command> )
EOF
```

The recipe clears inherited Git repository and index settings inside its subprocess so the detached checkout and its checks use their own Git state. It stops before creating a worktree if the source cannot be rediscovered at the resolved root. The tree comparison rejects a reviewed patch that changed files outside the selected manifest. The content check rejects missing files, wrong symlink targets, executable-mode drift, and checkout/filter conversions; resolve a mismatch rather than treating an index match as byte-level proof. The snapshot applies literal matching to the enumerated filenames without exporting it to the build or test commands, which may use their own Git globs and exclusions. If another writer changes the selected source during capture, stop and recapture a stable snapshot.

Before running the build or tests, resolve disposable targets under the [Pre-Verification Check](./proof-integrity.md#pre-verification-check). Cleanup removes only the invocation-owned scratch checkout and artifacts. Never stash, reset, stage, or overwrite the caller's files or index for this proof.

If checkout creation or removal fails, preserve the scratch root for inspection. Report the verification result separately from incomplete cleanup and include the retained path. A cleanup failure makes the recipe exit nonzero even when verification passed.

A clean pass of the materialized owned change is the proof. A failure there, while the local tree stays green, requires investigation: surrounding WIP may have masked the break, or the isolated environment may differ. State the base SHA, selected paths, snapshot tree, patch/source mode, and actual checks in the verification evidence.
