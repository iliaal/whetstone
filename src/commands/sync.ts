import { defineCommand } from "citty"
import os from "os"
import path from "path"
import { loadClaudeHome } from "../parsers/claude-home"
import { syncToOpenCode } from "../sync/opencode"
import { syncToCodex } from "../sync/codex"
import { expandHome } from "../utils/resolve-home"

const validTargets = ["opencode", "codex"] as const
type SyncTarget = (typeof validTargets)[number]

function isValidTarget(value: string): value is SyncTarget {
  return (validTargets as readonly string[]).includes(value)
}

const sensitivePatterns = /key|token|secret|password|credential|api_key/i

/** Check if MCP server env vars, or headers OpenCode sync copies, might contain secrets */
function hasPotentialSecrets(mcpServers: Record<string, unknown>, target: SyncTarget): boolean {
  for (const server of Object.values(mcpServers)) {
    if (!server) continue
    const { command, env, headers } = server as {
      command?: string
      env?: Record<string, string>
      headers?: Record<string, string>
    }
    if (env) {
      for (const key of Object.keys(env)) {
        if (sensitivePatterns.test(key)) return true
      }
    }
    // OpenCode sync copies headers only for servers without a command; Codex sync skips those servers.
    if (target === "opencode" && !command && headers) {
      for (const key of Object.keys(headers)) {
        if (sensitivePatterns.test(key) || /auth/i.test(key)) return true
      }
    }
  }
  return false
}

function resolveOutputRoot(target: SyncTarget): string {
  switch (target) {
    case "opencode":
      return path.join(os.homedir(), ".config", "opencode")
    case "codex":
      return path.join(os.homedir(), ".codex")
  }
}

export default defineCommand({
  meta: {
    name: "sync",
    description: "Sync Claude Code skills (~/.claude/) and user MCP servers (~/.claude.json) to OpenCode or Codex",
  },
  args: {
    target: {
      type: "string",
      required: true,
      description: "Target: opencode | codex",
    },
    claudeHome: {
      type: "string",
      alias: "claude-home",
      description: "Path to Claude home (default: ~/.claude). MCP servers of another home come from the .claude.json inside it",
    },
  },
  async run({ args }) {
    if (!isValidTarget(args.target)) {
      throw new Error(`Unknown target: ${args.target}. Use one of: ${validTargets.join(", ")}`)
    }

    const claudeHome = expandHome(args.claudeHome ?? path.join(os.homedir(), ".claude"))
    const config = await loadClaudeHome(claudeHome)

    if (hasPotentialSecrets(config.mcpServers, args.target)) {
      console.warn(
        "Warning: MCP servers contain env vars or headers that may include secrets (API keys, tokens).\n" +
        "   These will be copied to the target config. Review before sharing the config file.",
      )
    }

    console.log(
      `Syncing ${config.skills.length} skills, ${Object.keys(config.mcpServers).length} MCP servers...`,
    )

    const outputRoot = resolveOutputRoot(args.target)

    switch (args.target) {
      case "opencode":
        await syncToOpenCode(config, outputRoot)
        break
      case "codex":
        await syncToCodex(config, outputRoot)
        break
    }

    console.log(`Done. Synced to ${args.target}: ${outputRoot}`)
  },
})
