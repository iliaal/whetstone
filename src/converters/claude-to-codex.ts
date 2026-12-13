import { formatFrontmatter } from "../utils/frontmatter"
import type { ClaudeAgent, ClaudeCommand, ClaudePlugin } from "../types/claude"
import type { CodexBundle, CodexGeneratedSkill } from "../types/codex"
import type { ClaudeToOpenCodeOptions } from "./claude-to-opencode"

export type ClaudeToCodexOptions = ClaudeToOpenCodeOptions

const CODEX_DESCRIPTION_MAX_LENGTH = 1024

export function convertClaudeToCodex(
  plugin: ClaudePlugin,
  _options: ClaudeToCodexOptions,
): CodexBundle {
  if (plugin.hooks?.hooks.SubagentStart?.length) {
    console.warn("Warning: skipping Claude SubagentStart hooks: Codex conversion installs skills and prompts, without Claude hook execution.")
  }
  const promptNames = new Set<string>()
  const skillDirs = plugin.skills.map((skill) => ({
    name: skill.name,
    sourceDir: skill.sourceDir,
  }))

  const usedSkillNames = new Set<string>(skillDirs.map((skill) => normalizeName(skill.name)))
  const commandSkills: CodexGeneratedSkill[] = []
  const invocableCommands = plugin.commands.filter((command) => !command.disableModelInvocation)
  const promptNameList = invocableCommands.map((command) => uniqueName(normalizeName(command.name), promptNames))
  // A slash reference resolves by the command's own name, not its normalized prompt name, so
  // /foo:bar and /foo-bar each reach their own prompt (foo-bar and foo-bar-2 when foo:bar comes
  // first) and a dropped foo:bar is left alone. Any other slash word (a URL route such as
  // `/users`) has no prompt.
  const commandPrompts = new Map<string, string>()
  invocableCommands.forEach((command, index) => {
    const commandName = command.name
    if (!commandPrompts.has(commandName)) commandPrompts.set(commandName, promptNameList[index])
  })
  const prompts = invocableCommands.map((command, index) => {
    const commandSkill = convertCommandSkill(command, usedSkillNames, commandPrompts)
    commandSkills.push(commandSkill)
    const content = renderPrompt(command, commandSkill.name, commandPrompts)
    return { name: promptNameList[index], content }
  })

  const agentSkills = plugin.agents.map((agent) => convertAgent(agent, usedSkillNames, commandPrompts))
  const generatedSkills = [...commandSkills, ...agentSkills]

  return {
    pluginName: plugin.manifest.name,
    prompts,
    skillDirs,
    generatedSkills,
    mcpServers: plugin.mcpServers,
  }
}

function convertAgent(
  agent: ClaudeAgent,
  usedNames: Set<string>,
  commandPrompts: Map<string, string>,
): CodexGeneratedSkill {
  const name = uniqueName(normalizeName(agent.name), usedNames)
  const description = sanitizeDescription(
    agent.description ?? `Converted from Claude agent ${agent.name}`,
  )
  const frontmatter: Record<string, unknown> = { name, description }

  let body = transformContentForCodex(agent.body.trim(), commandPrompts)
  if (agent.capabilities && agent.capabilities.length > 0) {
    const capabilities = agent.capabilities.map((capability) => `- ${capability}`).join("\n")
    body = `## Capabilities\n${capabilities}\n\n${body}`.trim()
  }
  if (body.length === 0) {
    body = `Instructions converted from the ${agent.name} agent.`
  }

  const content = formatFrontmatter(frontmatter, body)
  return { name, content }
}

function convertCommandSkill(
  command: ClaudeCommand,
  usedNames: Set<string>,
  commandPrompts: Map<string, string>,
): CodexGeneratedSkill {
  const name = uniqueName(normalizeName(command.name), usedNames)
  const frontmatter: Record<string, unknown> = {
    name,
    description: sanitizeDescription(
      command.description ?? `Converted from Claude command ${command.name}`,
    ),
  }
  const sections: string[] = []
  if (command.argumentHint) {
    sections.push(`## Arguments\n${command.argumentHint}`)
  }
  if (command.allowedTools && command.allowedTools.length > 0) {
    sections.push(`## Allowed tools\n${command.allowedTools.map((tool) => `- ${tool}`).join("\n")}`)
  }
  const transformedBody = transformTaskCalls(command.body.trim(), commandPrompts)
  sections.push(transformedBody)
  const body = sections.filter(Boolean).join("\n\n").trim()
  const content = formatFrontmatter(frontmatter, body.length > 0 ? body : command.body)
  return { name, content }
}

/**
 * Rewrite Claude Code invocation syntax for Codex:
 * 1. Task agent calls: Task agent-name(args) → Use the $agent-name skill to: args
 * 2. Slash commands: /command-name → /prompts:command-name, for commands converted to prompts
 * 3. .claude/ paths → .codex/
 * 4. Agent references: @agent-name → $agent-name skill
 */
function transformContentForCodex(body: string, commandPrompts: Map<string, string>): string {
  let result = body

  // Matches "Task repo-research-analyst(args)" and "- Task best-practices-researcher(args)".
  const taskPattern = /^(\s*-?\s*)Task\s+([a-z][a-z0-9-]*)\(([^)]+)\)/gm
  result = result.replace(taskPattern, (_match, prefix: string, agentName: string, args: string) => {
    const skillName = normalizeName(agentName)
    const trimmedArgs = args.trim()
    return `${prefix}Use the $${skillName} skill to: ${trimmedArgs}`
  })

  // Matches /command-name and /ns:command at the start of a word. A slash after any other
  // character (https://host, ./file, **/glob, ${DIR}/name, [dir]/name) is part of a URL or
  // path, and a dot followed by a word character (/file.md, //www.example.com) ends a file or
  // host name, not a command.
  const slashCommandPattern = /(?<=^|[\s(\[`"'])\/([a-z][a-z0-9_:-]*?)(?=[\s,"')\]}`]|\.(?!\w)|$)/gi
  result = result.replace(slashCommandPattern, (match, commandName: string) => {
    if (commandName.includes('/')) return match
    if (['dev', 'tmp', 'etc', 'usr', 'var', 'bin', 'home'].includes(commandName)) return match
    const promptName = commandPrompts.get(commandName)
    return promptName === undefined ? match : `/prompts:${promptName}`
  })

  result = result
    .replace(/~\/\.claude\//g, "~/.codex/")
    .replace(/\.claude\//g, ".codex/")

  const agentRefPattern = /@([a-z][a-z0-9-]*-(?:agent|reviewer|researcher|analyst|specialist|oracle|sentinel|guardian|strategist))/gi
  result = result.replace(agentRefPattern, (match, agentName: string, offset: number, input: string) => {
    const previous = input[offset - 1] ?? ""
    // An attached local part is an email, not an agent mention. Require a domain continuation
    // for punctuation local parts so Markdown emphasis such as _@code-reviewer_ still converts.
    const attachedWord = /[a-z0-9.+-]/i.test(previous)
    const attachedPunctuation = /[!#$%&'*+\/=?^_`{|}~"-]/.test(previous)
    const domainContinues = /^[a-z0-9-]*\.[a-z0-9-]+/i.test(input.slice(offset + match.length))
    if (attachedWord || (attachedPunctuation && domainContinues)) return match
    const skillName = normalizeName(agentName)
    return `$${skillName} skill`
  })

  return result
}

const transformTaskCalls = transformContentForCodex

function renderPrompt(command: ClaudeCommand, skillName: string, commandPrompts: Map<string, string>): string {
  const frontmatter: Record<string, unknown> = {
    description: command.description,
    "argument-hint": command.argumentHint,
  }
  const instructions = `Use the $${skillName} skill for this command and follow its instructions.`
  const transformedBody = transformTaskCalls(command.body, commandPrompts)
  const body = [instructions, "", transformedBody].join("\n").trim()
  return formatFrontmatter(frontmatter, body)
}

function normalizeName(value: string): string {
  const trimmed = value.trim()
  if (!trimmed) return "item"
  const normalized = trimmed
    .toLowerCase()
    .replace(/[\\/]+/g, "-")
    .replace(/[:\s]+/g, "-")
    .replace(/[^a-z0-9_-]+/g, "-")
    .replace(/-+/g, "-")
    .replace(/^-+|-+$/g, "")
  return normalized || "item"
}

function sanitizeDescription(value: string, maxLength = CODEX_DESCRIPTION_MAX_LENGTH): string {
  const normalized = value.replace(/\s+/g, " ").trim()
  if (normalized.length <= maxLength) return normalized
  const ellipsis = "..."
  return normalized.slice(0, Math.max(0, maxLength - ellipsis.length)).trimEnd() + ellipsis
}

function uniqueName(base: string, used: Set<string>): string {
  if (!used.has(base)) {
    used.add(base)
    return base
  }
  let index = 2
  while (used.has(`${base}-${index}`)) {
    index += 1
  }
  const name = `${base}-${index}`
  used.add(name)
  return name
}
