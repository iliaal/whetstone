import { formatFrontmatter } from "../utils/frontmatter"
import { convertMcpForOpenCode } from "../utils/opencode-mcp"
import { setOwn } from "../utils/own-property"
import type {
  ClaudeAgent,
  ClaudeCommand,
  ClaudeHooks,
  ClaudePlugin,
} from "../types/claude"
import type {
  OpenCodeBundle,
  OpenCodeCommandFile,
  OpenCodeConfig,
} from "../types/opencode"

export type PermissionMode = "none" | "broad" | "from-commands"

export type AgentMode = "primary" | "subagent"

export type ClaudeToOpenCodeOptions = {
  agentMode: AgentMode
  inferTemperature: boolean
  permissions: PermissionMode
}

const TOOL_MAP: Record<string, string> = {
  bash: "bash",
  read: "read",
  write: "write",
  edit: "edit",
  grep: "grep",
  glob: "glob",
  list: "list",
  webfetch: "webfetch",
  skill: "skill",
  patch: "patch",
  task: "task",
  question: "question",
  todowrite: "todowrite",
  todoread: "todoread",
}

// OpenCode permission -> the Claude Code tools it stands for. OpenCode checks write and edit as one.
const AGENT_PERMISSIONS: Record<string, string[]> = {
  bash: ["Bash"],
  read: ["Read"],
  edit: ["Edit", "Write"],
  grep: ["Grep"],
  glob: ["Glob"],
  webfetch: ["WebFetch"],
  websearch: ["WebSearch"],
  task: ["Agent"],
  skill: ["Skill"],
}

export function convertClaudeToOpenCode(
  plugin: ClaudePlugin,
  options: ClaudeToOpenCodeOptions,
): OpenCodeBundle {
  const agentFiles = plugin.agents.map((agent) => convertAgent(agent, options))
  const cmdFiles = convertCommands(plugin.commands)
  const mcp = plugin.mcpServers ? convertMcpForOpenCode(plugin.mcpServers) : undefined
  const plugins = plugin.hooks ? [convertHooks(plugin.hooks, plugin.manifest.name)] : []

  const config: OpenCodeConfig = {
    $schema: "https://opencode.ai/config.json",
    mcp: mcp && Object.keys(mcp).length > 0 ? mcp : undefined,
  }

  applyPermissions(config, plugin.commands, options.permissions)

  return {
    hookSource: plugin.hooks ? { name: plugin.manifest.name, root: plugin.root } : undefined,
    config,
    agents: agentFiles,
    commandFiles: cmdFiles,
    plugins,
    skillDirs: plugin.skills.map((skill) => ({ sourceDir: skill.sourceDir, name: skill.name })),
  }
}

function convertAgent(agent: ClaudeAgent, options: ClaudeToOpenCodeOptions) {
  const frontmatter: Record<string, unknown> = {
    description: agent.description,
    mode: options.agentMode,
  }

  const model = normalizeModel(agent.model)
  if (model) frontmatter.model = model

  if (options.inferTemperature) {
    const temperature = inferTemperature(agent)
    if (temperature !== undefined) {
      frontmatter.temperature = temperature
    }
  }

  frontmatter.permission = deniedPermissions(agent)

  const content = formatFrontmatter(frontmatter, rewriteClaudePaths(agent.body))

  return {
    name: agent.name,
    content,
  }
}

// Only denials: an agent's rules win over the user's own config, so an "allow" here could widen it.
function deniedPermissions({ tools, disallowedTools }: ClaudeAgent): Record<string, "deny"> | undefined {
  // Agent was called Task before. Skills only add instructions, so a tools list never takes them away.
  const names = (list: string[]) => new Set(list.map((name) => (name === "Task" ? "Agent" : name)))
  const allowed = tools && names([...tools, "Skill"])
  const removed = names(disallowedTools ?? [])
  const denied = Object.entries(AGENT_PERMISSIONS)
    .filter(([, claudeTools]) => !claudeTools.some((name) => (!allowed || allowed.has(name)) && !removed.has(name)))
  if (denied.length === 0) return undefined
  return Object.fromEntries(denied.map(([permission]) => [permission, "deny"]))
}

// Commands are written as individual .md files because opencode resolves commands by filename at runtime.
function convertCommands(commands: ClaudeCommand[]): OpenCodeCommandFile[] {
  const files: OpenCodeCommandFile[] = []
  for (const command of commands) {
    if (command.disableModelInvocation) continue
    const frontmatter: Record<string, unknown> = {
      description: command.description,
    }
    const model = normalizeModel(command.model)
    if (model) frontmatter.model = model
    const content = formatFrontmatter(frontmatter, rewriteClaudePaths(command.body))
    files.push({ name: command.name, content })
  }
  return files
}

function convertHooks(hooks: ClaudeHooks, pluginName: string) {
  if (!/^[a-z0-9][a-z0-9_-]*$/i.test(pluginName)) throw new Error("Invalid plugin name for hook installation")
  const supported: ClaudeHooks = { hooks: {} }
  const skipRecorder = pluginName === "whetstone" && Boolean(hooks.hooks.SubagentStart?.length)
  for (const [event, matchers] of Object.entries(hooks.hooks)) {
    if (event === "SubagentStart") {
      console.warn("Warning: skipping Claude SubagentStart hooks: the OpenCode adapter has no subagent-start context equivalent.")
      continue
    }
    // These events only prune Whetstone's subagent queue, which is unused once the recorder is skipped.
    if (skipRecorder && (event === "PostToolUseFailure" || event === "PermissionDenied")
      && matchers.every((m) => Array.isArray(m?.hooks) && m.hooks.every((h) => h?.type === "command" && h.command === 'bash "${CLAUDE_PLUGIN_ROOT}/hooks/discard-subagent.sh"'))) {
      console.warn(`Warning: skipping Whetstone's ${event} queue cleanup: the subagent queue is not used in OpenCode.`)
      continue
    }
    if (event !== "PreToolUse" && event !== "PostToolUse") {
      throw new Error(`OpenCode conversion does not support Claude hook event ${event}`)
    }
    for (const matcher of matchers) {
      if (typeof matcher !== "object" || matcher === null || !Array.isArray(matcher.hooks)) {
        throw new Error(`Invalid ${event} hook matcher: expected an object with a hooks array`)
      }
      if (matcher.matcher && matcher.matcher !== "*") new RegExp(matcher.matcher)
      const retained = []
      for (const hook of matcher.hooks) {
        if (typeof hook !== "object" || hook === null || Array.isArray(hook)) throw new Error(`Invalid ${event} hook: expected an object`)
        if (hook.type !== "command") throw new Error(`OpenCode conversion does not support ${hook.type} hooks`)
        if (skipRecorder && event === "PreToolUse" && hook.command === 'bash "${CLAUDE_PLUGIN_ROOT}/hooks/inject-skills.sh"') {
          console.warn("Warning: skipping Whetstone's paired skill recorder: automatic per-task skill context is unavailable in OpenCode; prompts will not be queued.")
          continue
        }
        if (hook.timeout !== undefined && (!Number.isFinite(hook.timeout) || hook.timeout <= 0)) {
          throw new Error("Hook timeout must be a positive number")
        }
        retained.push(hook)
      }
      if (retained.length > 0) {
        supported.hooks[event] ??= []
        supported.hooks[event].push({ ...matcher, hooks: retained })
      }
    }
  }
  const supportPath = `../.whetstone/${pluginName}`
  return {
    name: "converted-hooks.ts",
    content: `import { fileURLToPath } from "node:url"
import { createHooks } from ${JSON.stringify(`${supportPath}/opencode-hooks.ts`)}

export default async function ({ directory }: { directory: string }) {
  const root = fileURLToPath(new URL(${JSON.stringify(`${supportPath}/plugin/`)}, import.meta.url))
  return createHooks(${JSON.stringify(supported)}, root, directory)
}`,
  }
}

function rewriteClaudePaths(body: string): string {
  return body
    .replace(/~\/\.claude\//g, "~/.config/opencode/")
    .replace(/\.claude\//g, ".opencode/")
}

// Claude Code's model aliases (e.g. `model: haiku`) -> the newest model of that family OpenCode lists.
// Update these when new model generations are released: OpenCode removes models that models.dev marks
// deprecated, and an agent or command that names a removed one fails with "Model not found".
const CLAUDE_MODEL_ALIASES = new Map([
  ["haiku", "claude-haiku-5-5"],
  ["sonnet", "claude-sonnet-5-5"],
  ["opus", "claude-opus-5-5"],
  ["fable", "claude-fable-5-2"],
  ["best", "claude-opus-5-5"],
  ["opusplan", "claude-sonnet-5-5"],
])

function normalizeModel(source: string | undefined): string | undefined {
  if (!source || source.includes("/")) return source
  // OpenCode lists no [1m] variants.
  const model = source.trim().replace(/\[1m\]$/i, "")
  const name = model.toLowerCase()
  if (name === "inherit") return undefined
  const alias = CLAUDE_MODEL_ALIASES.get(name)
  if (alias) {
    const resolved = `anthropic/${alias}`
    console.warn(
      `Warning: model alias "${source}" mapped to "${resolved}". ` +
        `Update CLAUDE_MODEL_ALIASES if a newer version is available.`,
    )
    return resolved
  }
  if (/^claude-/.test(model)) return `anthropic/${model}`
  if (/^(gpt-|o1-|o3-)/.test(model)) return `openai/${model}`
  if (/^gemini-/.test(model)) return `google/${model}`
  return `anthropic/${model}`
}

function inferTemperature(agent: ClaudeAgent): number | undefined {
  const sample = `${agent.name} ${agent.description ?? ""}`.toLowerCase()
  if (/(review|audit|security|sentinel|oracle|lint|verification|guardian)/.test(sample)) {
    return 0.1
  }
  if (/(plan|planning|architecture|strategist|analysis|research)/.test(sample)) {
    return 0.2
  }
  if (/(doc|readme|changelog|editor|writer)/.test(sample)) {
    return 0.3
  }
  if (/(brainstorm|creative|ideate|design|concept)/.test(sample)) {
    return 0.6
  }
  return 0.3
}

function applyPermissions(
  config: OpenCodeConfig,
  commands: ClaudeCommand[],
  mode: PermissionMode,
) {
  if (mode === "none") return

  const sourceTools = [
    "read",
    "write",
    "edit",
    "bash",
    "grep",
    "glob",
    "list",
    "webfetch",
    "skill",
    "patch",
    "task",
    "question",
    "todowrite",
    "todoread",
  ]
  let enabled = new Set<string>()
  const patterns: Record<string, Set<string>> = {}

  if (mode === "broad") {
    enabled = new Set(sourceTools)
  } else {
    for (const command of commands) {
      if (!command.allowedTools) continue
      for (const tool of command.allowedTools) {
        const parsed = parseToolSpec(tool)
        if (!parsed.tool) continue
        enabled.add(parsed.tool)
        if (parsed.pattern) {
          const normalizedPattern = normalizePattern(parsed.tool, parsed.pattern)
          if (!patterns[parsed.tool]) patterns[parsed.tool] = new Set()
          patterns[parsed.tool].add(normalizedPattern)
        }
      }
    }
  }

  const permission: Record<string, "allow" | "deny" | Record<string, "allow" | "deny">> = {}
  const tools: Record<string, boolean> = {}

  for (const tool of sourceTools) {
    tools[tool] = mode === "broad" ? true : enabled.has(tool)
  }

  if (mode === "broad") {
    for (const tool of sourceTools) {
      permission[tool] = "allow"
    }
  } else {
    for (const tool of sourceTools) {
      const toolPatterns = patterns[tool]
      if (toolPatterns && toolPatterns.size > 0) {
        const patternPermission: Record<string, "allow" | "deny"> = { "*": "deny" }
        for (const pattern of toolPatterns) {
          setOwn(patternPermission, pattern, "allow")
        }
        permission[tool] = patternPermission
      } else {
        permission[tool] = enabled.has(tool) ? "allow" : "deny"
      }
    }
  }

  if (enabled.has("write") || enabled.has("edit")) {
    if (typeof permission.edit === "string") permission.edit = "allow"
    if (typeof permission.write === "string") permission.write = "allow"
  }
  if (patterns.write || patterns.edit) {
    const combined = new Set<string>()
    for (const pattern of patterns.write ?? []) combined.add(pattern)
    for (const pattern of patterns.edit ?? []) combined.add(pattern)
    const combinedPermission: Record<string, "allow" | "deny"> = { "*": "deny" }
    for (const pattern of combined) {
      setOwn(combinedPermission, pattern, "allow")
    }
    permission.edit = combinedPermission
    permission.write = combinedPermission
  }

  config.permission = permission
  config.tools = tools
}

function parseToolSpec(raw: string): { tool: string | null; pattern?: string } {
  const trimmed = raw.trim()
  if (!trimmed) return { tool: null }
  const open = trimmed.indexOf("(")
  const namePart = open === -1 ? trimmed : trimmed.slice(0, open)
  const patternPart = open === -1 ? "" : trimmed.slice(open + 1)
  const name = namePart.trim().toLowerCase()
  const tool = Object.hasOwn(TOOL_MAP, name) ? TOOL_MAP[name] : null
  if (!patternPart) return { tool }
  const normalizedPattern = patternPart.endsWith(")")
    ? patternPart.slice(0, -1).trim()
    : patternPart.trim()
  return { tool, pattern: normalizedPattern }
}

// Claude reads `:*` as a wildcard only at the end of a Bash rule; any other colon is literal.
function normalizePattern(tool: string, pattern: string): string {
  if (tool === "bash" && pattern.endsWith(":*")) {
    return `${pattern.slice(0, -2)} *`.trim()
  }
  return pattern
}
