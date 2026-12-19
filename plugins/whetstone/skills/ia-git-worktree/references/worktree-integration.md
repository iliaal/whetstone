# Worktree integration

## Dependency Provenance

Never satisfy a worktree's gitignored dependency directory with a symlink to another checkout's. Generated autoloaders and module resolvers compute the application base directory from the *real* location of their own files, so the link resolves back into the donor tree and every first-party class or module loads from there: your worktree's edits never execute, new files appear as "not found", and config comes from the other tree's `.env`. Give the worktree a real directory: `cp -al <donor>/vendor "$WT/vendor"` (hard links: same inodes, near-zero disk, correct base dir) for a read-only harness, or a full dereferencing copy / real install whenever anything will write into it, because with hard links a package-manager write edits the donor too. Assert it once rather than assuming: print the resolved file path of one first-party symbol and confirm it names the worktree.

Give each worktree its own build output directory. Build tools name workspace-member artifacts without the checkout path, so worktrees that share one target (`CARGO_TARGET_DIR`, a shared `build/`) overwrite each other's artifacts; the result is a stale binary or a compile error about code the current worktree does not contain. To keep the cache saving across worktrees, use a compiler cache whose hashing ignores the checkout path.


## Environment Detection

Before creating worktrees, detect the execution context:

1. **Worktree support and permissions?** Inspect the installed `git worktree` commands and effective permissions before choosing a workflow. Check whether permitted operations allow writes to both the destination and repository administration data, resolving the common directory with `git rev-parse --git-common-dir`. Environment variables and path prefixes alone do not establish that worktrees are unavailable. Preserve requested isolation. If an isolated checkout is unavailable, serialize only in an exclusively owned checkout when that satisfies the task; otherwise report the limitation. Do not switch branches in a shared checkout as a fallback.
2. **Bare repo?** If `git rev-parse --is-bare-repository` returns true, use the manager's normal `create --no-env <branch> <base>` command. The destination is `<common-git-directory>/.worktrees/<branch>`. Confirm that location against the resolved common Git directory. The manager preserves path, base-commit, ownership, and cleanup checks from the bare repository or its linked checkouts. Creation never copies environment files, and `copy-env` refuses because no main checkout exists. No `.gitignore` or main-checkout marker is written in the bare repository.

Adapt the workflow to the detected context rather than failing with a generic error.

### Harness-supplied worktrees

Check whether the harness offers its own worktree capability, such as a session worktree tool or worktree isolation for subagents, and choose deliberately. A worktree created outside the harness is state the harness cannot see, place, or clean up. A harness-supplied tree may lack the manager's guarantees: the session-ownership ID that blocks cleanup of other sessions' trees, the untrusted-base mode that skips checkout hooks and environment copying, the fresh-base fetch into a private ref, and the effective-exclude check. When choosing the harness capability, name which of these guarantees the task gives up. A harness-supplied tree may be cut from the primary checkout or the default branch, so compare `git rev-parse HEAD` in it with the intended base SHA before editing.

When a worker inherits context from another checkout, include the parent and worker repository roots in the handoff. Verify the worker's root with `git rev-parse --show-toplevel` and pin the intended starting SHA there. Translate a parent-checkout file path to a repository-relative path, resolve it from the worker root, and reread the worker's file before relying on inherited content or line numbers. Check containment after resolving symlinks and stop on an escaping path or a missing required file in the worker. Keep paths to explicitly authorized external artifacts pointing to those artifacts.


## Integration with Workflows

### Code review (`/ia-review` in Claude Code)

1. Check current branch
2. If ALREADY on target branch -> stay there, no worktree needed; for a PR target, first confirm `git rev-parse HEAD` equals `gh pr view <pr> --json headRefOid -q .headRefOid`, and on a mismatch refetch or review `gh pr diff <pr>`
3. If DIFFERENT branch -> Ask via AskUserQuestion (Claude Code; load with ToolSearch `select:AskUserQuestion` if not loaded) or request_user_input (Codex); fall back to numbered options in chat. Options: 1) review in a new worktree 2) switch branch in place

### Plan execution (`/ia-work` in Claude Code)

Always offer choice:
1. New branch on current worktree (live work)
2. Worktree (parallel work)


## Branch Completion

When work in a worktree is done, verify tests pass, then present exactly 3 options. Ask via AskUserQuestion (Claude Code; load with ToolSearch `select:AskUserQuestion` if not loaded) or request_user_input (Codex); fall back to numbered options in chat. An answer that auto-continued on idle, or a result saying the user may be away or nobody answered, is not a choice: merge and push nothing, report the branch and worktree as awaiting a decision, and re-ask when the user returns.

1. **Merge locally**: merge into the base branch and verify the result. If authorized, remove the worktree before deleting its merged branch.
2. **Push + PR**: push branch, create PR with `gh pr create`, keep worktree until merged
3. **Keep as-is**: leave branch and worktree for later
Discarding is never offered as an option. Delete the branch and worktree only when the user asks for it explicitly, and require typing "discard" to confirm first. No silent discards.

For cleanup, keep lifecycle ownership exclusive from inspection through removal. Stop other processes that could use or write the tree. Bind each approved name to its registered path, checkout and administrative identity, and HEAD. After confirmation, re-resolve each name and verify the same identity, current-checkout exclusion, and ownership. Refuse assume-unchanged or skip-worktree index entries without clearing their flags. Recheck tracked, untracked, and ignored status with fsmonitor disabled immediately before plain `git worktree remove`. Stop if any check fails and preserve files that appeared after inspection.

### Local merge and recovery

1. For an authorized ordinary merge, use a shell without an inherited `GIT_INDEX_FILE`. Require exclusive ownership of the base checkout and a clean tracked working tree and index. Set `base_ref` to the approved full destination ref (`refs/heads/<branch>`). Pin the selected feature commit as `feature_sha`. Require `git symbolic-ref -q HEAD` to return exactly `base_ref` before merging, after merging, and before recovery or cleanup. A detached HEAD or another branch at the same commit fails this check.

   Record `integration_base=$(git rev-parse --verify HEAD)`. Merge the pinned commit and require exit zero. Record `integration_head=$(git rev-parse --verify HEAD)`. Before testing or declaring a no-op, require no pending `MERGE_HEAD`, successful empty output from `git ls-files --unmerged`, a clean tracked tree and index, and success from `git merge-base --is-ancestor "$feature_sha" "$integration_head"`. A conflict can leave HEAD unchanged. If any step fails, stop and report the merge state. Preserve both checkouts and branches without rollback or cleanup.
2. Preserve the feature branch and worktree until post-merge checks pass. Run the applicable checks against the integrated checkout. On success, finish here. For authorized cleanup, require the feature checkout to remain on the intended branch at `feature_sha` and the base to remain at `integration_head`. Remove the worktree first under the cleanup rules above. If cleanup fails, is declined, or leaves the tree registered, keep the branch. Before authorized branch deletion, recheck both refs against the pinned commits. Stop on drift or if `git branch -d -- "$feature_branch"` refuses deletion.

   If post-merge checks fail, diagnose the failure. If they fail after a no-op (`integration_head` equals `integration_base`), report the failing baseline and skip recovery.
3. Before recovery, confirm HEAD still equals `integration_head` and the tracked working tree and index remain clean. Preserve test-generated or intervening changes; if they prevent safe recovery, report the blocker instead of overwriting them.
4. Reverse the complete integrated tree, including every commit delivered by a fast-forward, using an inverse patch in this owned checkout:

   ```bash
   bash -s -- "$integration_base" "$integration_head" "$base_ref" <<'BASH'
   set -euo pipefail
   if [[ -v GIT_INDEX_FILE ]]; then
       printf '%s\n' 'Use the checkout native index for rollback. GIT_INDEX_FILE is set.' >&2
       exit 1
   fi
   base=$1
   integrated=$2
   destination=${3:?}
   root=$(git rev-parse --show-toplevel)
   cd -- "$root"
   verify_destination() {
       test "$(git symbolic-ref -q HEAD)" = "$destination"
       test "$(git rev-parse HEAD)" = "$integrated"
   }
   verify_destination
   expected_tree=$(git rev-parse --verify "$base^{tree}")
   integrated_tree=$(git rev-parse --verify "$integrated^{tree}")
   scratch=$(mktemp -d)
   trap 'rm -rf -- "$scratch"' EXIT
   git ls-files -v -z > "$scratch/index-flags"
   if LC_ALL=C grep -zq '^[a-zS] ' "$scratch/index-flags"; then
       printf '%s\n' 'Cannot verify tracked state with hidden index entries' >&2
       exit 1
   else
       test "$?" -eq 1
   fi
   status=$(git -c core.fsmonitor=false -c core.ignoreStat=false status --porcelain \
       --untracked-files=no --ignore-submodules=none)
   test -z "$status"
   if test "$integrated_tree" = "$expected_tree"; then
       printf '%s\n' 'Integrated tree already matches the captured base'
       exit 0
   fi
   patch="$scratch/inverse.patch"
   git diff --binary --no-ext-diff --no-textconv --no-relative --no-color \
       --ignore-submodules=none --submodule=short --src-prefix=a/ --dst-prefix=b/ \
       "$integrated" "$base" -- > "$patch"
   GIT_INDEX_FILE="$scratch/index" git read-tree "$integrated"
   GIT_INDEX_FILE="$scratch/index" git apply --cached --whitespace=nowarn "$patch"
   preview_tree=$(GIT_INDEX_FILE="$scratch/index" git write-tree)
   test "$preview_tree" = "$expected_tree"
   git apply --check --index --whitespace=nowarn "$patch"
   verify_destination
   git apply --index --whitespace=nowarn "$patch"
   staged_tree=$(git write-tree)
   test "$staged_tree" = "$expected_tree"
   verify_destination
   git commit -m "Revert failed feature integration"
   test "$(git symbolic-ref -q HEAD)" = "$destination"
   actual_tree=$(git rev-parse --verify 'HEAD^{tree}')
   test "$actual_tree" = "$expected_tree"
   BASH
   ```

   The child shell stops when any check or operation fails. Explicit diff settings preserve gitlinks and patch prefixes despite local configuration. The private index checks the complete inverse before applying it to the checkout. If an operation fails after real staging begins, report the resulting index and working-tree state before any further recovery. Comparing tree OIDs also detects a commit hook changing the staged result.

5. Inspect the exact rollback commit and verify any initialized submodule checkouts match the restored gitlinks before running the applicable checks. Applying the patch restores recorded gitlinks without changing those submodule checkouts. Report the recovery after verifying the tree and tests, and keep the feature branch for diagnosis.

`git revert -m 1 HEAD` can succeed on an ordinary commit, but reverting only the tip of a multi-commit fast-forward leaves earlier feature changes integrated. Capturing the base and reversing the complete integration avoids that partial recovery for either merge topology.


## Change Summary

When completing work in a worktree (before merge or PR), output a structured summary; omit any section with nothing to report:

```
CHANGES MADE:
- src/routes/tasks.ts: Added validation middleware

THINGS I DIDN'T TOUCH (intentionally):
- src/routes/auth.ts: Has similar validation gap but out of scope

POTENTIAL CONCERNS:
- The Zod schema is strict -- rejects extra fields. Confirm this is desired.
```

The "DIDN'T TOUCH" section prevents reviewers from wondering whether adjacent issues were missed or intentionally deferred.


## Hooks and Local Excludes

Before writing any git hook, check `git config core.hooksPath`; Husky repos ignore `.git/hooks/` entirely. Personal tooling excludes go in `$(git rev-parse --git-path info/exclude)`, never the tracked `.gitignore`. Details: [hooks-and-excludes.md](./hooks-and-excludes.md)

In a linked worktree `.git` is a file, so every `.git/<state-file>` test is wrong: `test -f .git/MERGE_HEAD` reports "no merge in progress" in the middle of a conflict, because per-worktree state lives in the common dir under `worktrees/<name>/`. Ask the plumbing instead: `git rev-parse -q --verify MERGE_HEAD` for the state, `git rev-parse --git-path <file>` for the path. Same for `REBASE_HEAD`, `CHERRY_PICK_HEAD`, and hook paths.
