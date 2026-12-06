#!/usr/bin/env bash
# SessionStart hook — show available internal commands at session start.

cat <<'EOF'
{
  "additionalContext": "<session-commands>Available internal commands for this project: /sync-from-repos, /audit-plugin, /release, /announce, /write-skill, /prune-sync-log</session-commands>"
}
EOF
