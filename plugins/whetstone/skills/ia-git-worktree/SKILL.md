---
name: ia-git-worktree
class: tool
description: >-
  Git worktrees without damage to other checkouts: fresh base, untrusted
  branches, shared stash and index, safe removal. Use when creating, listing,
  switching, or cleaning up worktrees, or when work needs an isolated branch
  or a separate checkout for a review.
---

# Git worktrees

If the task already runs in a worktree and does not ask for another one, work there and ignore the rest.

## Create

Take the base from the remote and leave the user's checkout alone:

```bash
git fetch origin main
git worktree add --no-track -b <branch> ../<repository>-<name> origin/main
```

- Use the repository's real default branch and its existing place for worktrees. A place inside the repository must be ignored; if it is not, add it to `$(git rev-parse --path-format=absolute --git-path info/exclude)`, not to `.gitignore`.
- A new worktree has no `.env` and no installed dependencies. Copy or install what the task needs. Do not link `node_modules`, `vendor`, or a build directory from another checkout: code from the wrong tree can run without an error.
- **Untrusted code** (a pull request, a fork): `git worktree add` runs the `post-checkout` hook, and `core.hooksPath` can point into the checked-out tree. Use `git -c core.hooksPath=/dev/null worktree add ...`, copy no `.env`, and install only with scripts turned off.

## Work

- Run commands with `git -C <tree>` or `env -C <tree>`. A `cd` that outlives its command sends the next one to the wrong tree.
- All worktrees share one stash and all branches. Do not use `git stash` there; save a patch file.
- Push the commit you made by its SHA. `HEAD` in another checkout is another commit, and `--force-with-lease` does not notice.
- A worktree you did not create in this session is read-only.

## Remove

Check `git -C <tree> status --porcelain --ignored` and for commits that exist nowhere else. Then run `git worktree remove <tree>` without `--force`; delete the branch separately with `git branch -d` if that was asked for. If Git refuses, report why. After untrusted code has run in a worktree, look for symlinks in `$(git rev-parse --git-common-dir)/worktrees` before `git worktree prune`: prune follows them and empties their targets.

## Read when it applies

- Several agents or sessions in one repository: [worktree-manager.sh](./scripts/worktree-manager.sh) records which session owns a tree and copies `.env` files. Read [troubleshooting.md](./references/troubleshooting.md) before using it.
- Committing beside someone else's changes: [commit-ownership.md](./references/commit-ownership.md).
- Shared dependencies, bare repositories, local merges and recovery: [worktree-integration.md](./references/worktree-integration.md).
- Installing a hook, local ignore rules: [hooks-and-excludes.md](./references/hooks-and-excludes.md).
- Reviewing a pull request in a worktree: [workflow-examples.md](./references/workflow-examples.md).
