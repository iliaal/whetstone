# The manager script

```bash
SKILL_DIR="<absolute path of this skill's directory>";
M="$SKILL_DIR/scripts/worktree-manager.sh"
WORKTREE_SESSION_ID=<token> bash "$M" create [--no-env] <branch> <base>
printf 'y\n' | WORKTREE_SESSION_ID=<token> bash "$M" cleanup <name>
```

Substitute this skill's real absolute directory for `SKILL_DIR` before running; `${CLAUDE_PLUGIN_ROOT}` is not substituted inside reference files or exported to Bash.

- Choose one unique token and write it in front of **every** call. An `export` does not survive to the next shell call of an agent, and cleanup refuses a tree without the matching token. Never take over another session's token.
- `cleanup` asks for confirmation; pipe the `y` only when the removal was asked for. Without input it removes nothing and still exits 0, and so does `create` for a directory that exists. Check with `git worktree list`.
- Name the base without `origin/`: `create x main` fetches; `create x origin/main` uses the possibly old tracking ref. Without a base, `create` uses the default branch that `origin` reports, then the cached `origin/HEAD`, then a local `main`, or `master` when there is no local `main`.
- `create` always makes a new branch in `<root>/.worktrees`. Cleanup keeps the branch, so the same name fails the second time.
- It copies every `.env*` file except `.env.example` (`.envrc` too) for the default branch or a local branch that contains the fetched commit. `cleanup` then refuses the tree until those ignored files are gone.
- `--no-env` skips the copies and the checkout hooks. Use it for untrusted code, and never run `copy-env` there.
- Other commands: `list`, `switch <name>` (prints the path), `copy-env <name>`.

## Troubleshooting

### "Worktree already exists"

The script offers to print its path. This does not transfer ownership or change the caller's working directory.

### "Refusing current or unowned worktree"

The tree is the current one, or the token does not match. Run cleanup with the main checkout as workdir. Obtain its path from `list`; `git rev-parse --show-toplevel` inside a linked checkout returns that linked checkout, not the main one.

```bash
SKILL_DIR="<absolute path of this skill's directory>";
printf 'y\n' | WORKTREE_SESSION_ID=<token> env -C "$main_checkout" bash "$SKILL_DIR/scripts/worktree-manager.sh" cleanup feature-name
```

### .env files missing in worktree?

If a worktree was created without .env files (e.g., via raw `git worktree add`, `--no-env`, or a base that exists only on `origin`), copy them only when the tree holds no third-party code; never copy into a PR or fork review tree. Existing files and symlinks in the worktree are skipped, not overwritten; remove a stale copy first to refresh it:

```bash
SKILL_DIR="<absolute path of this skill's directory>";
bash "$SKILL_DIR/scripts/worktree-manager.sh" copy-env feature-name
```

Use the main path shown by `list` for commands aimed at the main checkout:

```bash
env -C "$main_checkout" git status --short
```

### Cleanup refuses a tree

Supply explicit names and the `WORKTREE_SESSION_ID` set before creation. Do not reuse another session's token. Preserve any dirty, untracked, or ignored files, including copied environment files and dependencies; arrange their disposition under user authority before retrying. A locked tree remains protected by Git. A clean tree from this session can be removed after confirming no process uses it.

Do not reach for `git worktree prune` to clear a stale entry after a linked worktree has run agent or third-party code. Code in a linked worktree can write the shared Git directory, and prune follows a symlink planted at `$(git rev-parse --git-common-dir)/worktrees` or at any entry inside it, then deletes the contents of the directory it points to (observed on Git 2.56.0 with both forms). List that directory with `ls -la` first, remove every symlink there with `unlink` (never `rm -r`, and never a trailing slash on the link name), and only then prune. `git worktree remove` refused a swapped-in symlink entry in the same test and left its target intact.

### Tree-scanning tests fail with phantom offenders?

A worktree under `.worktrees/` is a full second checkout inside the repository. Git excludes hide it from Git, while a test that walks the tree with `rglob` or `find` still sees it. A hygiene test can therefore report offenders that repeat known-good files under the worktree prefix. Check `git worktree list` before debugging one. Remove only this session's clean trees through the manager or run the suite from a checkout that contains no nested worktree. For parallel suites, create the worktrees outside the repository with plain `git worktree add`; the script cannot do that.

---

## Branch from a fresh remote base (manager-script behavior)

Do not run these steps manually; the script runs them. Read only when debugging the resolved fetched commit or the local-ref fallback.

When creating a worktree's branch from the default branch (`main`/`master`), the local base may be ahead of `origin/<base>` due to another session, worktree, or background task. Branching from local HEAD silently carries those unrelated commits into the new feature branch and the eventual PR. Checking out `<base>` in the caller's working tree to update it first is worse: it silently switches the user's active branch out from under them, which is why the script never does that.

The script fetches `refs/heads/<base>` from `origin` into a private ref, pins that commit, removes the ref, and creates the branch from the commit. It never checks out the caller's branch. If the fetch fails, it uses the local branch of that name, or the tracking ref when the base was given as `origin/<base>`; git's `fatal:` lines before a successful fallback are harmless.

A narrow `remote.origin.fetch` refspec can leave remote-tracking refs frozen even after an explicit branch fetch succeeds. `FETCH_HEAD` is also shared between linked checkouts, so another fetch can overwrite it. The manager uses its own private destination, pins that SHA, removes its ref, and verifies the created checkout against the SHA. It does not assume `origin/<base>` was updated. For separate claims about remote-tracking history, check `git config --get-all remote.origin.fetch` and fetch an explicit destination refspec first.

### Start from unpushed local commits

If the task requires local commits, inspect the intended branch for unrelated work. Pin the full local SHA with `git rev-parse --verify "refs/heads/$base^{commit}"`. Stop if resolution fails. With the session ID set, pass that SHA as the manager's base using `create --no-env <new-branch> <full-sha>`. Before editing, verify the new tree belongs to this session and its `git rev-parse HEAD` equals the pinned SHA. Stop on any mismatch.
