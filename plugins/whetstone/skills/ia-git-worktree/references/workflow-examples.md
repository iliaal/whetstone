# Reviewing a pull request in a worktree

```bash
# <token>: one unique value, repeated in front of every manager call
# Fetch the PR head into a review ref; the caller's checkout and branches stay untouched.
# On GitHub, pull/<n>/head also resolves fork PRs. A same-named branch on origin may be unrelated.
git fetch --no-tags origin "+pull/123/head:refs/review/pr-123"
# Pass the review ref as the base. Without it the manager branches from origin's default branch.
# Its own `git fetch origin refs/review/pr-123` fails (no such remote ref) and it
# falls back to the local ref, which is the intended base. For untrusted PR code,
# --no-env disables checkout hooks for creation and skips credential copying. Do not run copy-env, and
# install dependencies only with lifecycle scripts and plugins disabled (npm ci --ignore-scripts,
# composer install --no-scripts --no-plugins) or not at all:
# Substitute the real absolute path of this skill's directory for SKILL_DIR:
SKILL_DIR="<absolute path of this skill's directory>";
WORKTREE_SESSION_ID=<token> bash "$SKILL_DIR/scripts/worktree-manager.sh" create --no-env pr-123-feature-name refs/review/pr-123

# Apply the returned path to each review command's workdir:
target=$(bash "$SKILL_DIR/scripts/worktree-manager.sh" switch pr-123-feature-name)
env -C "$target" git status --short

# A successful fetch is not proof. Treat the worktree as the PR head only when the review
# ref and the worktree's branch both equal headRefOid; ask refs, not the worktree HEAD
# (shared mutable state). On a mismatch (wrong ref, or the PR gained commits), stop,
# review `gh pr diff 123` hunks instead, and say so in the review's coverage notes:
pr_head=$(gh pr view 123 --json headRefOid -q .headRefOid)
[ "$(git rev-parse refs/review/pr-123)" = "$pr_head" ] \
  && [ "$(git rev-parse pr-123-feature-name)" = "$pr_head" ] \
  || { echo "review ref is not the PR head; review gh pr diff 123 instead" >&2; exit 1; }

# After integrating work and disposing of generated/ignored files with authorization:
printf 'y\n' | WORKTREE_SESSION_ID=<token> bash "$SKILL_DIR/scripts/worktree-manager.sh" cleanup pr-123-feature-name
```
