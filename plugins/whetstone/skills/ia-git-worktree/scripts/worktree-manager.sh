#!/bin/bash

# Git Worktree Manager
# Handles creating, listing, switching, and cleaning up Git worktrees

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

COMMON_DIR=$(realpath -- "$(git rev-parse --git-common-dir)")
CURRENT_GIT_DIR=$(realpath -- "$(git rev-parse --git-dir)")
COMMON_BARE=$(git --git-dir="${COMMON_DIR}" rev-parse --is-bare-repository)
CURRENT_BARE=$(git rev-parse --is-bare-repository)
if [[ "${CURRENT_BARE}" == true ]]; then
  CURRENT_ROOT="${COMMON_DIR}"
else
  CURRENT_ROOT=$(git rev-parse --show-toplevel)
fi
if [[ "${COMMON_BARE}" == true ]]; then
  GIT_ROOT="${COMMON_DIR}"
else
  if [[ "$CURRENT_GIT_DIR" == "$COMMON_DIR" ]]; then
    GIT_ROOT="$CURRENT_ROOT"
  elif [[ -f "$COMMON_DIR/whetstone-main-root" ]]; then
    IFS= read -r GIT_ROOT < "$COMMON_DIR/whetstone-main-root"
  else
    IFS= read -r main_record < <(git worktree list --porcelain)
    GIT_ROOT=${main_record#worktree }
  fi
  [[ "$(git -C "$GIT_ROOT" rev-parse --show-toplevel)" == "$GIT_ROOT" ]] || {
    echo "Error: main checkout unavailable; run create from the main checkout first" >&2
    exit 1
  }
  ROOT_COMMON_DIR=$(git -C "$GIT_ROOT" rev-parse --git-common-dir)
  if [[ "$ROOT_COMMON_DIR" != /* ]]; then
    ROOT_COMMON_DIR="$GIT_ROOT/$ROOT_COMMON_DIR"
  fi
  [[ "$(realpath -- "$ROOT_COMMON_DIR")" == "$COMMON_DIR" ]] || {
    echo "Error: cannot resolve the main worktree safely" >&2
    exit 1
  }
fi
WORKTREE_DIR="$GIT_ROOT/.worktrees"

resolve_worktree() {
  local name="$1" candidate registered registry
  git check-ref-format --branch "$name" >/dev/null 2>&1 || return 1
  candidate=$(realpath -e -- "$WORKTREE_DIR/$name") || return 1
  [[ "$candidate" == "$WORKTREE_DIR/"* ]] || return 1
  registry=$(git worktree list --porcelain) || return 1
  while IFS= read -r registered; do
    if [[ "$registered" == "worktree $candidate" ]]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done <<< "$registry"
  return 1
}

ensure_scratch_excluded() {
  local scratch="$1" exclude="${COMMON_DIR}/info/exclude" resolved_exclude last_byte
  [[ "${COMMON_BARE}" == false ]] || return 0
  if git -C "${GIT_ROOT}" check-ignore -q -- "${scratch}"; then
    return 0
  elif [[ $? -ne 1 ]]; then
    return 1
  fi
  resolved_exclude=$(realpath -m -- "${exclude}") || return 1
  if [[ "${resolved_exclude}" != "${exclude}" ]]; then
    echo "Error: refusing a redirected Git exclude path: ${exclude}" >&2
    return 1
  fi
  if ! grep -qxF '/.worktrees/' "${exclude}" 2>/dev/null; then
    mkdir -p -- "${exclude%/*}"
    if [[ -s "${exclude}" ]]; then
      last_byte=$(tail -c 1 -- "${exclude}") || return 1
      if [[ -n "${last_byte}" ]]; then
        printf '\n' >>"${exclude}"
      fi
    fi
    printf '%s\n' '/.worktrees/' >>"${exclude}"
  fi
  if ! git -C "${GIT_ROOT}" check-ignore -q -- "${scratch}"; then
    echo "Error: cannot exclude ${scratch} without changing project ignore rules" >&2
    return 1
  fi
}

copy_env_files() {
  local worktree_path="$1"
  local source name dest tmp copied=0 skipped=0

  if [[ "${COMMON_BARE}" == true ]]; then
    echo "Error: bare repositories have no main checkout for environment files" >&2
    return 1
  fi

  echo -e "${BLUE}Copying environment files...${NC}"

  # Destinations sit directly in the worktree root, so the root is the only parent to check.
  if [[ -L "$worktree_path" || "$(realpath -e -- "$worktree_path")" != "$worktree_path" ]]; then
    echo -e "  ${RED}Refusing env copy into redirected worktree path: $worktree_path${NC}" >&2
    return 1
  fi

  for source in "$GIT_ROOT"/.env*; do
    [[ -e "$source" || -L "$source" ]] || continue
    name=${source##*/}
    [[ "$name" != ".env.example" ]] || continue
    if [[ -L "$source" || ! -f "$source" ]]; then
      echo -e "  ${YELLOW}Skipped $name: not a regular file in the main checkout${NC}"
      skipped=$((skipped + 1))
      continue
    fi
    dest="$worktree_path/$name"
    # Checked-out content controls the destination; a committed symlink there would redirect the write.
    if [[ -e "$dest" || -L "$dest" ]]; then
      echo -e "  ${YELLOW}Skipped $name: already present in the worktree (remove it first to refresh)${NC}"
      skipped=$((skipped + 1))
      continue
    fi
    tmp=$(mktemp "$worktree_path/.whetstone-env.XXXXXXXXXX") || return 1
    if ! cat -- "$source" >"$tmp"; then
      rm -f -- "$tmp"
      return 1
    fi
    mv -n -- "$tmp" "$dest" || :
    if [[ -e "$tmp" || -L "$dest" || ! -f "$dest" ]]; then
      rm -f -- "$tmp"
      echo -e "  ${YELLOW}Skipped $name: destination appeared during copy${NC}"
      skipped=$((skipped + 1))
      continue
    fi
    echo -e "  ${GREEN}✓ Copied $name${NC}"
    copied=$((copied + 1))
  done

  if [[ $((copied + skipped)) -eq 0 ]]; then
    echo -e "  ${YELLOW}ℹ️  No .env files found in main repository${NC}"
    return
  fi
  echo -e "  ${GREEN}✓ Copied $copied environment file(s), skipped $skipped${NC}"
}

# Env files go only to the default branch or to a local branch that already contains
# the fetched commit. A branch that exists only on a remote is someone else's code even
# on origin, and PR heads, fork remotes, tags, and raw SHAs can carry fork commits.
# Callers must decide before creating any ref, or a new branch named after the base vouches for itself.
# Ask origin first so a server-side default rename is seen; the cached origin/HEAD
# is the offline fallback. Read the full ref: --short output is disambiguated
# against other refs, so a pushed tag can change the shortened spelling.
remote_default_branch() {
  local default line
  while IFS= read -r line; do
    if [[ "$line" == "ref: refs/heads/"*$'\t'HEAD ]]; then
      line=${line#ref: refs/heads/}
      printf '%s\n' "${line%$'\t'HEAD}"
      return 0
    fi
  done < <(GIT_TERMINAL_PROMPT=0 git ls-remote --symref origin HEAD 2>/dev/null)
  default=$(git symbolic-ref --quiet refs/remotes/origin/HEAD 2>/dev/null) || return 1
  [[ "$default" == refs/remotes/origin/?* ]] || return 1
  printf '%s\n' "${default#refs/remotes/origin/}"
}

# The base for create without one. Git allows a branch name that starts with "-", which
# git fetch would read as an option, so a name that --branch rejects is not used.
default_base_branch() {
  local default
  if default=$(remote_default_branch) && git check-ref-format --branch "$default" >/dev/null 2>&1; then
    printf '%s\n' "$default"
  elif ! git show-ref --verify --quiet refs/heads/main && git show-ref --verify --quiet refs/heads/master; then
    printf 'master\n'
  else
    printf 'main\n'
  fi
}

base_is_trusted_branch() {
  local base="$1" base_sha="$2" default
  case "$base" in
    refs/*|pull/*|merge-requests/*) return 1 ;;
  esac
  git check-ref-format --branch "$base" >/dev/null 2>&1 || return 1
  [[ -n "$base_sha" ]] || return 1
  if default=$(remote_default_branch); then
    [[ "$base" == "$default" || "$base" == "origin/$default" ]] && return 0
  elif ! git remote get-url origin >/dev/null 2>&1; then
    # Without an origin remote, no one else can have pushed a main or master here.
    case "$base" in
      main|master) return 0 ;;
    esac
  fi
  git show-ref --verify --quiet "refs/heads/$base" || return 1
  git merge-base --is-ancestor "$base_sha" "refs/heads/$base"
}

create_worktree() {
  local copy_env=1 args=()
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --no-env) copy_env=0 ;;
      *) args+=("$1") ;;
    esac
    shift
  done
  local branch_name="${args[0]:-}"
  local from_branch="${args[1]:-}"
  if [[ -z "$branch_name" ]]; then
    echo -e "${RED}Error: Branch name required${NC}"
    exit 1
  fi

  git check-ref-format --branch "$branch_name" >/dev/null || return 1
  if [[ -L "$WORKTREE_DIR" ]]; then
    echo "Error: refusing a symlinked worktree directory" >&2
    return 1
  fi

  local worktree_path="$WORKTREE_DIR/$branch_name"
  if [[ "$(realpath -m -- "$worktree_path")" != "$worktree_path" ]]; then
    echo "Error: refusing redirected worktree path: $worktree_path" >&2
    return 1
  fi

  if [[ -d "$worktree_path" ]]; then
    echo -e "${YELLOW}Worktree already exists at: $worktree_path${NC}"
    echo -e "Switch to it instead? (y/n)"
    # No stdin (agent/CI): read fails, set -e would abort. Empty answer = decline.
    read -r response || response=""
    if [[ "$response" == "y" ]]; then
      switch_worktree "$branch_name"
    fi
    return
  fi

  [[ -n "$from_branch" ]] || from_branch=$(default_base_branch)

  echo -e "${BLUE}Creating worktree: $branch_name${NC}"
  echo "  From: $from_branch"
  echo "  Path: $worktree_path"

  # Fetch a fresh remote base without touching the caller's checkout.
  echo -e "${BLUE}Fetching $from_branch from origin...${NC}"
  local base_sha fetch_marker fetch_ref base_valid=0 base_from_branch=0 branch_like=0
  fetch_marker=$(mktemp "${TMPDIR:-/tmp}/whetstone-fetch.XXXXXXXXXX") || return 1
  fetch_ref="refs/whetstone/fetch/${fetch_marker##*/}"
  case "$from_branch" in
    refs/*|pull/*|merge-requests/*|origin/*) ;;
    *) git check-ref-format --branch "$from_branch" >/dev/null 2>&1 && branch_like=1 ;;
  esac
  # GIT_TERMINAL_PROMPT=0: fail fast instead of hanging on a credential
  # prompt blocking on an inherited tty. A non-zero exit (offline, no
  # remote) falls back to the local branch ref below.
  # FETCH_HEAD is shared by linked worktrees; a private destination binds this fetch.
  # An unqualified name resolves a same-named tag before the branch, even with
  # --no-tags, so branch names are fetched as refs/heads/ first.
  if [[ "$branch_like" == 1 ]] &&
    GIT_TERMINAL_PROMPT=0 git fetch --no-tags --refmap= origin "refs/heads/$from_branch:$fetch_ref" 2>/dev/null; then
    base_sha=$(git rev-parse --verify "$fetch_ref^{commit}") && base_valid=1 && base_from_branch=1
  elif GIT_TERMINAL_PROMPT=0 git fetch --no-tags --refmap= origin "$from_branch:$fetch_ref"; then
    base_sha=$(git rev-parse --verify "$fetch_ref^{commit}") && base_valid=1
  else
    echo -e "${YELLOW}Fetch failed; branching from local $from_branch instead${NC}"
    if [[ "$branch_like" == 1 ]] && git show-ref --verify --quiet "refs/heads/$from_branch"; then
      base_sha=$(git rev-parse --verify "refs/heads/$from_branch^{commit}") && base_valid=1 && base_from_branch=1
    elif [[ "$from_branch" == origin/* ]] && git show-ref --verify --quiet "refs/remotes/$from_branch"; then
      base_sha=$(git rev-parse --verify "refs/remotes/$from_branch^{commit}") && base_valid=1 && base_from_branch=1
    else
      base_sha=$(git rev-parse --verify --end-of-options "$from_branch^{commit}") && base_valid=1
    fi
  fi
  git update-ref -d "$fetch_ref" || return 1
  rm -- "$fetch_marker" || return 1
  [[ "$base_valid" == 1 ]] || return 1

  local checkout_trusted=0
  if [[ "${copy_env}" == 1 && "${base_from_branch}" == 1 ]] && base_is_trusted_branch "${from_branch}" "${base_sha}"; then
    checkout_trusted=1
  fi

  ensure_scratch_excluded ".worktrees/${branch_name}/"
  mkdir -p "$WORKTREE_DIR"
  if [[ "${COMMON_BARE}" == false ]]; then
    printf '%s\n' "$GIT_ROOT" > "$COMMON_DIR/whetstone-main-root"
  fi

  echo -e "${BLUE}Creating worktree...${NC}"
  if [[ "${checkout_trusted}" == 1 ]]; then
    git worktree add -b "${branch_name}" "${worktree_path}" "${base_sha}"
  else
    git -c core.hooksPath=/dev/null worktree add -b "${branch_name}" "${worktree_path}" "${base_sha}"
  fi
  [[ "$(git -C "$worktree_path" rev-parse HEAD)" == "$base_sha" ]] || {
    echo "Error: created worktree does not match fetched/local base $base_sha" >&2
    return 1
  }

  if [[ -n "${WORKTREE_SESSION_ID:-}" ]]; then
    printf '%s\n' "$WORKTREE_SESSION_ID" > "$(git -C "$worktree_path" rev-parse --git-path whetstone-owner)"
  else
    echo "Set WORKTREE_SESSION_ID before create to enable session-owned cleanup." >&2
  fi

  if [[ "${COMMON_BARE}" == true ]]; then
    echo -e "${YELLOW}Skipped .env copy: bare repository has no main checkout${NC}"
  elif [[ "${copy_env}" == 0 ]]; then
    echo -e "${YELLOW}Skipped .env copy (--no-env)${NC}"
  elif [[ "${checkout_trusted}" == 1 ]]; then
    copy_env_files "$worktree_path"
  else
    echo -e "${YELLOW}Skipped .env copy: $from_branch is not the default branch or a local branch containing this commit.${NC}"
    echo "  Treat this tree as untrusted: no credentials, no dependency lifecycle scripts."
  fi

  echo -e "${GREEN}✓ Worktree created successfully!${NC}"
  echo "  Base commit: $base_sha"
  echo ""
  echo "Run commands with this worktree as their workdir:"
  printf 'env -C %q <command>\n' "$worktree_path"
  echo ""
}

list_worktrees() {
  git worktree list
}

switch_worktree() {
  local worktree_name="$1"

  if [[ -z "$worktree_name" ]]; then
    list_worktrees >&2
    echo "Return the path of which worktree? (enter name)" >&2
    read -r worktree_name || worktree_name=""
  fi

  resolve_worktree "$worktree_name" || {
    echo "Error: registered worktree not found: $worktree_name" >&2
    return 1
  }
}

copy_env_to_worktree() {
  local worktree_name="$1"
  local worktree_path

  if [[ -z "$worktree_name" ]]; then
    local current_dir="$CURRENT_ROOT"
    if [[ "$current_dir" == "$WORKTREE_DIR"/* ]]; then
      worktree_path="$current_dir"
      worktree_name=$(basename "$worktree_path")
      echo -e "${BLUE}Detected current worktree: $worktree_name${NC}"
    else
      echo -e "${YELLOW}Usage: worktree-manager.sh copy-env [worktree-name]${NC}"
      echo "Or run from within a worktree to copy to current directory"
      list_worktrees
      return 1
    fi
  else
    if ! worktree_path=$(resolve_worktree "$worktree_name"); then
      echo -e "${RED}Error: Worktree not found: $worktree_name${NC}"
      list_worktrees
      return 1
    fi
  fi

  copy_env_files "$worktree_path"
  echo ""
}

check_clean_owned_worktree() {
  local worktree_path="$1" current_root="$CURRENT_ROOT" owner_file status
  if [[ "$CURRENT_BARE" == false ]]; then
    current_root=$(git rev-parse --show-toplevel) || return 1
  fi
  owner_file=$(git -C "$worktree_path" rev-parse --git-path whetstone-owner) || return 1
  if [[ "$current_root" == "$worktree_path" || ! -f "$owner_file" || "$(cat "$owner_file")" != "$WORKTREE_SESSION_ID" ]]; then
    echo "Refusing current or unowned worktree: $worktree_path" >&2
    return 1
  fi
  if git -C "$worktree_path" ls-files -v -z | LC_ALL=C grep -z '^[a-zS] ' >/dev/null; then
    echo "Refusing worktree with assume-unchanged or skip-worktree index entries: $worktree_path" >&2
    return 1
  else
    local scan_status=("${PIPESTATUS[@]}")
    [[ "${scan_status[0]}" == 0 && "${scan_status[1]}" == 1 ]] || return 1
  fi
  status=$(git -C "$worktree_path" -c core.fsmonitor=false -c core.ignoreStat=false \
    status --porcelain --untracked-files=all --ignored=matching) || return 1
  if [[ -n "$status" ]]; then
    echo "Refusing worktree with tracked, untracked, or ignored changes: $worktree_path" >&2
    return 1
  fi
}

worktree_cleanup_identity() {
  local worktree_path="$1" git_dir head
  git_dir=$(git -C "$worktree_path" rev-parse --absolute-git-dir) || return 1
  head=$(git -C "$worktree_path" rev-parse --verify HEAD) || return 1
  stat -c '%d:%i' -- "$worktree_path" "$git_dir" || return 1
  stat -c '%d:%i:%w:%z' -- "$git_dir/whetstone-owner" || return 1
  printf '%s\n' "$head"
}

cleanup_worktrees() {
  if [[ $# -eq 0 || -z "${WORKTREE_SESSION_ID:-}" ]]; then
    echo "Usage: set WORKTREE_SESSION_ID before create; cleanup <owned-name> [owned-name...]" >&2
    return 1
  fi
  local name index worktree_path approved_path current_identity response
  local names=("$@") to_remove=() identities=()
  for name in "${names[@]}"; do
    worktree_path=$(resolve_worktree "$name") || return 1
    for approved_path in "${to_remove[@]}"; do
      if [[ "$approved_path" == "$worktree_path" ]]; then
        echo "Refusing duplicate cleanup path: $worktree_path" >&2
        return 1
      fi
    done
    check_clean_owned_worktree "$worktree_path" || return 1
    current_identity=$(worktree_cleanup_identity "$worktree_path") || return 1
    to_remove+=("$worktree_path")
    identities+=("$current_identity")
  done
  printf 'Remove these session-owned clean worktrees?\n'
  printf '  %s\n' "${to_remove[@]}"
  echo "Confirm no process is using them. Remove? (y/n)"
  read -r response || response=""
  [[ "$response" == y ]] || return 0
  for index in "${!to_remove[@]}"; do
    name=${names[index]}
    if ! worktree_path=$(resolve_worktree "$name") || [[ "$worktree_path" != "${to_remove[index]}" ]]; then
      echo "Refusing worktree whose registered path changed after confirmation: $name" >&2
      return 1
    fi
    if ! current_identity=$(worktree_cleanup_identity "$worktree_path") || [[ "$current_identity" != "${identities[index]}" ]]; then
      echo "Refusing worktree whose checkout or revision changed after confirmation: $worktree_path" >&2
      return 1
    fi
    check_clean_owned_worktree "$worktree_path" || return 1
    git worktree remove "$worktree_path" || return 1
    printf 'Removed: %s\n' "$worktree_path"
  done
}

main() {
  local command="${1:-list}"

  case "$command" in
    create)
      shift
      create_worktree "$@"
      ;;
    list|ls)
      list_worktrees
      ;;
    switch|go)
      switch_worktree "${2:-}"
      ;;
    copy-env|env)
      copy_env_to_worktree "${2:-}"
      ;;
    cleanup|clean)
      shift
      cleanup_worktrees "$@"
      ;;
    help)
      show_help
      ;;
    *)
      echo -e "${RED}Unknown command: $command${NC}"
      echo ""
      show_help
      exit 1
      ;;
  esac
}

show_help() {
  cat << EOF
Git Worktree Manager

Usage: worktree-manager.sh <command> [options]

Commands:
  create [--no-env] <branch-name> [from-branch]
                                      Create new worktree (from-branch defaults to
                                      origin's default branch, else main or master)
  list | ls                           List all worktrees
  switch | go [name]                  Print registered worktree path for caller workdir
  copy-env | env [name]               Copy .env files from main repo to worktree
                                      (if name omitted, uses current worktree)
  cleanup | clean <name> [...]        Remove named clean worktrees owned by WORKTREE_SESSION_ID
  help                                Show this help message

Bare Repositories:
  - Create worktrees in <common-git-directory>/.worktrees/<branch-name>
  - No main checkout exists: create never copies env files; copy-env refuses
  - Ownership, path checks, and cleanup safeguards remain enabled

Environment Files:
  - On create, copies .env, .env.local, .env.test, etc. only when from-branch
    is the default branch, or a local branch that already contains the fetched
    commit, and --no-env is absent; remote-only branches (origin included),
    PR refs (pull/*, refs/*), fork remotes, tags, and SHAs get no env files
  - Skips .env.example (should be in git) and non-regular or symlinked sources
  - Never overwrites or follows an existing file or symlink in the worktree;
    remove the worktree copy first to refresh it with 'copy-env'
  - New copies are mode 600
  - Pass --no-env for any branch that holds third-party code
  - Creation disables checkout hooks for --no-env and untrusted bases

Examples:
  worktree-manager.sh create feature-login
  worktree-manager.sh create feature-auth develop
  worktree-manager.sh create --no-env pr-123 refs/review/pr-123
  worktree-manager.sh switch feature-login
  worktree-manager.sh copy-env feature-login
  worktree-manager.sh copy-env                   # copies to current worktree
  worktree-manager.sh cleanup feature-login
  worktree-manager.sh list

EOF
}

main "$@"
