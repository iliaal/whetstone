#!/usr/bin/env bash
# init-plan.sh: scaffold a durable task plan
# Usage: bash init-plan.sh [task-name] [--force]
#
# Creates .plan/task_plan.md at the repository root of the working
# directory (the working directory itself outside a repository)
# Adds .plan/ to that root's .gitignore when needed
# Refuses to overwrite a task_plan.md that still has unchecked tasks
# unless --force is given.

set -euo pipefail

if [[ ${GIT_DIR+x} || ${GIT_WORK_TREE+x} || ${GIT_COMMON_DIR+x} || ${GIT_INDEX_FILE+x} ]]; then
    echo "ERROR: unset alternate Git checkout and index settings before initializing a plan." >&2
    exit 2
fi

IN_REPOSITORY=1
if ! ROOT=$(git rev-parse --show-toplevel 2>/dev/null); then
    ROOT=$(pwd -P)
    IN_REPOSITORY=0
fi
SKILL_ROOT=$(cd "$(dirname "$0")/.." && pwd -P)
# Check the working directory too: a skill installed inside a git checkout
# resolves ROOT to that checkout's root, which lies outside SKILL_ROOT.
for dir in "$(pwd -P)/" "$ROOT/"; do
    case "$dir" in
        "$SKILL_ROOT"/*)
            echo "ERROR: run from the project working tree, not the skill directory ($SKILL_ROOT)." >&2
            exit 2
            ;;
    esac
done
PLAN_DIR="$ROOT/.plan"
GITIGNORE="$ROOT/.gitignore"
FORCE=0
TASK_NAME="Unnamed Task"
for arg in "$@"; do
    case "$arg" in
        --force) FORCE=1 ;;
        *) TASK_NAME="$arg" ;;
    esac
done
DATE=$(date +%Y-%m-%d)

command -v flock >/dev/null 2>&1 || {
    echo "ERROR: flock is required to initialize a plan safely." >&2
    exit 1
}
# Lock before creating the scratch directory or changing its ignore rule.
exec {plan_lock}<"$ROOT"
flock -x "${plan_lock}"

PLAN_FILE="${PLAN_DIR}/task_plan.md"
if [[ -L "$PLAN_DIR" || (-e "$PLAN_DIR" && ! -d "$PLAN_DIR") ]]; then
    echo "ERROR: $PLAN_DIR is not a directory." >&2
    exit 1
fi
if [[ -L "${PLAN_FILE}" || (-e "${PLAN_FILE}" && ! -f "${PLAN_FILE}") ]]; then
    echo "ERROR: ${PLAN_FILE} is not a regular file." >&2
    exit 1
fi

# Guard: an existing plan with unchecked tasks is live work in progress.
if [[ "${FORCE}" -ne 1 && -f "${PLAN_FILE}" ]]; then
    if grep -Eq '^[[:space:]]*([-*+]|[0-9]+[.)])[[:blank:]]+\[[[:blank:]]+\]' "${PLAN_FILE}"; then
        echo "ERROR: ${PLAN_FILE} has unchecked tasks." >&2
        echo "Same work continuing: update it in place. Different work: confirm which plan wins, then re-run with --force." >&2
        exit 1
    elif [[ $? -ne 1 ]]; then
        exit 1
    fi
fi

scratch_is_ignored() {
    local path
    for path in .plan/ .plan/task_plan.md .plan/.init.lock; do
        git -C "$ROOT" check-ignore --quiet -- "$path" || return "$?"
    done
}

already_ignored=0
if (( IN_REPOSITORY )); then
    tracked_scratch=$(git -C "$ROOT" ls-files -- .plan)
    if [[ -n "$tracked_scratch" ]]; then
        echo "ERROR: .plan/ contains tracked files." >&2
        exit 1
    fi
    if scratch_is_ignored; then
        already_ignored=1
    elif [[ $? -ne 1 ]] || grep -Eq '^(\.?/)?\.plan/$|^!/?\.plan(/|$)' "$GITIGNORE" 2>/dev/null; then
        echo "ERROR: existing ignore rules do not exclude .plan/ and its scratch files." >&2
        exit 1
    fi
elif grep -qxF '.plan/' "$GITIGNORE" 2>/dev/null; then
    already_ignored=1
fi

if (( ! already_ignored )); then
    if [[ -L "$GITIGNORE" || (-e "$GITIGNORE" && ! -f "$GITIGNORE") ]]; then
        echo "ERROR: $GITIGNORE is not a regular file." >&2
        exit 1
    fi
    if [[ -s "$GITIGNORE" ]]; then
        ignore_last_byte=$(tail -c 1 "$GITIGNORE")
        if [[ -n "${ignore_last_byte}" ]]; then
            printf '\n' >>"$GITIGNORE"
        fi
    fi
    printf '%s\n' '.plan/' >>"$GITIGNORE"
    if (( IN_REPOSITORY )) && ! scratch_is_ignored; then
        echo "ERROR: could not exclude .plan/ and its scratch files." >&2
        exit 1
    fi
    echo "Added .plan/ to ${GITIGNORE}"
fi

mkdir -p "${PLAN_DIR}"
TEMP_PLAN=$(mktemp "${PLAN_DIR}/.task_plan.XXXXXXXXXX")
trap 'rm -f -- "${TEMP_PLAN}"' EXIT
cat >"${TEMP_PLAN}" <<EOF
# Plan: ${TASK_NAME}

**Created:** ${DATE}

## Approach

[1-3 sentences: what and why]

## Scope

- **In**: [what's included]
- **Out**: [what's explicitly excluded]

## Next Step

[one line: the phase and task to resume on]

## Phase 1: [Name]

**Status**: pending
**Files**: [specific files owned by this phase]

**Tasks**:
- [ ] [Verb-first atomic task]

**Verify**: [specific test command or assertion]
**Exit**: [clear done definition]

## Open Questions

- [Only genuinely blocking unknowns]

## Error Log

| Attempt | What Failed | Why | Next Action |
|---------|-------------|-----|-------------|
EOF
mv -f -- "${TEMP_PLAN}" "${PLAN_FILE}"

echo "Created ${PLAN_DIR}/ with:"
echo "  - task_plan.md"
