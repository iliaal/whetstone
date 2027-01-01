import { realpath, stat } from "fs/promises"
import path from "path"
import { parseFrontmatter } from "../utils/frontmatter"
import { isWithin, lstatIfExists, pathExists, readJson, readText, walkFiles } from "../utils/files"
import { isValidSkillName } from "../utils/symlink"
import { setOwn } from "../utils/own-property"
import type {
  ClaudeAgent,
  ClaudeCommand,
  ClaudeHooks,
  ClaudeManifest,
  ClaudeMcpServer,
  ClaudePlugin,
  ClaudeSkill,
} from "../types/claude"

const PLUGIN_MANIFEST = path.join(".claude-plugin", "plugin.json")

export async function loadClaudePlugin(inputPath: string): Promise<ClaudePlugin> {
  const root = await resolveClaudeRoot(inputPath)
  const realRoot = await realpath(root)
  const manifestPath = await requireContained(realRoot, path.join(root, PLUGIN_MANIFEST), "plugin manifest")
  if (!manifestPath) throw new Error(`Could not find ${PLUGIN_MANIFEST} under ${inputPath}`)
  const manifest = await readJson<ClaudeManifest>(manifestPath)
  if (!isValidSkillName(manifest.name)) {
    throw new Error(`Invalid plugin name ${JSON.stringify(manifest.name)} in ${manifestPath}`)
  }

  const agents = await loadAgents(await resolveComponentDirs(root, realRoot, "agents", manifest.agents))
  const commands = await loadCommands(await resolveComponentDirs(root, realRoot, "commands", manifest.commands))
  const skills = await loadSkills(await resolveComponentDirs(root, realRoot, "skills", manifest.skills))
  const hooks = await loadHooks(root, realRoot, manifest.hooks)

  const mcpServers = await loadMcpServers(root, realRoot, manifest)

  return {
    root,
    manifest,
    agents,
    commands,
    skills,
    hooks,
    mcpServers,
  }
}

async function resolveClaudeRoot(inputPath: string): Promise<string> {
  const absolute = path.resolve(inputPath)
  const manifestAtPath = path.join(absolute, PLUGIN_MANIFEST)
  if (await pathExists(manifestAtPath)) {
    return absolute
  }

  if (absolute.endsWith(PLUGIN_MANIFEST)) {
    return path.dirname(path.dirname(absolute))
  }

  if (absolute.endsWith("plugin.json")) {
    return path.dirname(path.dirname(absolute))
  }

  throw new Error(`Could not find ${PLUGIN_MANIFEST} under ${inputPath}`)
}

async function loadAgents(agentsDirs: string[]): Promise<ClaudeAgent[]> {
  const files = await collectMarkdownFiles(agentsDirs)

  const agents: ClaudeAgent[] = []
  for (const file of files) {
    const raw = await readText(file)
    const { data, body } = parseFrontmatter(raw)
    const name = componentName(data.name, path.basename(file, ".md"), "agent", file)
    agents.push({
      name,
      description: data.description as string | undefined,
      capabilities: data.capabilities as string[] | undefined,
      model: data.model as string | undefined,
      tools: parseAgentTools(data.tools),
      disallowedTools: parseAgentTools(data.disallowedTools),
      body: body.trim(),
      sourcePath: file,
    })
  }
  return agents
}

async function loadCommands(commandsDirs: string[]): Promise<ClaudeCommand[]> {
  const files = await collectMarkdownFiles(commandsDirs, { excludeSupportDirs: true })

  const commands: ClaudeCommand[] = []
  for (const file of files) {
    const raw = await readText(file)
    const { data, body } = parseFrontmatter(raw)
    const name = componentName(data.name, path.basename(file, ".md"), "command", file)
    const allowedTools = parseAllowedTools(data["allowed-tools"])
    const disableModelInvocation = data["disable-model-invocation"] === true ? true : undefined
    commands.push({
      name,
      description: data.description as string | undefined,
      argumentHint: data["argument-hint"] as string | undefined,
      model: data.model as string | undefined,
      allowedTools,
      disableModelInvocation,
      body: body.trim(),
      sourcePath: file,
    })
  }
  return commands
}

async function loadSkills(skillsDirs: string[]): Promise<ClaudeSkill[]> {
  const entries = await collectFiles(skillsDirs)
  const skillFiles = entries.filter((file) => path.basename(file) === "SKILL.md")
  const skills: ClaudeSkill[] = []
  for (const file of skillFiles) {
    const raw = await readText(file)
    const { data } = parseFrontmatter(raw)
    const name = componentName(data.name, path.basename(path.dirname(file)), "skill", file)
    const disableModelInvocation = data["disable-model-invocation"] === true ? true : undefined
    skills.push({
      name,
      description: data.description as string | undefined,
      disableModelInvocation,
      sourceDir: path.dirname(file),
      skillPath: file,
    })
  }
  return skills
}

async function loadHooks(
  root: string,
  realRoot: string,
  hooksField?: ClaudeManifest["hooks"],
): Promise<ClaudeHooks | undefined> {
  const hookConfigs: ClaudeHooks[] = []

  const defaultPath = path.join(root, "hooks", "hooks.json")
  const loadedPaths = new Set<string>()
  if (await requireContained(realRoot, defaultPath, "hooks path")) {
    hookConfigs.push(await readJson<ClaudeHooks>(defaultPath))
    loadedPaths.add(defaultPath)
  }

  if (hooksField) {
    if (typeof hooksField === "string" || Array.isArray(hooksField)) {
      const hookPaths = toPathList(hooksField)
      for (const hookPath of hookPaths) {
        const resolved = resolveWithinRoot(root, hookPath, "hooks path")
        if (!loadedPaths.has(resolved) && await requireContained(realRoot, resolved, "hooks path")) {
          hookConfigs.push(await readJson<ClaudeHooks>(resolved))
          loadedPaths.add(resolved)
        }
      }
    } else {
      hookConfigs.push(hooksField)
    }
  }

  if (hookConfigs.length === 0) return undefined
  return mergeHooks(hookConfigs)
}

async function loadMcpServers(
  root: string,
  realRoot: string,
  manifest: ClaudeManifest,
): Promise<Record<string, ClaudeMcpServer> | undefined> {
  const field = manifest.mcpServers
  if (field) {
    if (typeof field === "string" || Array.isArray(field)) {
      return mergeMcpConfigs(await loadMcpPaths(root, realRoot, field))
    }
    return field as Record<string, ClaudeMcpServer>
  }

  const mcpPath = path.join(root, ".mcp.json")
  if (await requireContained(realRoot, mcpPath, "mcpServers path")) {
    return readMcpConfig(mcpPath)
  }

  return undefined
}

// Reads an agent's tools or disallowedTools as Claude Code 2.1.358 does: undefined is no limit, and a
// value with no usable name is an empty list. Names split at spaces and commas outside (...), which the
// first ")" closes; a subagent gets or loses the whole tool for an entry with a rule, such as Bash(git *).
function parseAgentTools(value: unknown): string[] | undefined {
  if (value === undefined) return undefined
  const entries = (Array.isArray(value) ? value : [value])
    .filter((item): item is string => typeof item === "string")
    .flatMap((item) => item.match(/(?:[^ ,(]|\([^)]*\)?)+/g) ?? [])
    .map((entry) => entry.trim())
  if (entries.includes("*")) return undefined
  return entries.map((entry) => entry.replace(/^([^(]+)\(.*\)$/s, "$1"))
}

function parseAllowedTools(value: unknown): string[] | undefined {
  if (!value) return undefined
  if (Array.isArray(value)) {
    return value.map((item) => String(item))
  }
  if (typeof value === "string") {
    return splitToolList(value)
      .map((item) => item.trim())
      .filter(Boolean)
  }
  return undefined
}

// Split on commas outside matched parentheses so patterns like Bash(jq .a,.b) stay
// whole. An entry holding an unmatched "(" or ")" keeps the plain comma split.
function splitToolList(value: string): string[] {
  const unmatched = new Set<number>()
  const open: number[] = []
  for (let i = 0; i < value.length; i++) {
    if (value[i] === "(") open.push(i)
    else if (value[i] === ")" && open.pop() === undefined) unmatched.add(i)
  }
  for (const i of open) unmatched.add(i)

  const items: string[] = []
  let depth = 0
  let start = 0
  let malformed = false
  for (let i = 0; i <= value.length; i++) {
    const ch = value[i]
    if (i === value.length || (ch === "," && depth === 0)) {
      const entry = value.slice(start, i)
      if (malformed) for (const piece of entry.split(",")) items.push(piece)
      else items.push(entry)
      start = i + 1
      malformed = false
    } else if (unmatched.has(i)) malformed = true
    else if (ch === "(") depth++
    else if (ch === ")") depth--
  }
  return items
}

async function resolveComponentDirs(
  root: string,
  realRoot: string,
  defaultDir: string,
  custom?: string | string[],
): Promise<string[]> {
  const dirs = [path.join(root, defaultDir)]
  for (const entry of toPathList(custom)) {
    dirs.push(resolveWithinRoot(root, entry, `${defaultDir} path`))
  }
  const contained: string[] = []
  for (const dir of dirs) {
    if (await requireContained(realRoot, dir, `${defaultDir} path`)) contained.push(dir)
  }
  return contained
}

function toPathList(value?: string | string[]): string[] {
  if (!value) return []
  if (Array.isArray(value)) return value
  return [value]
}

type CollectMarkdownOptions = {
  excludeSupportDirs?: boolean
}

const SUPPORT_DIR_NAMES = new Set(["references", "assets", "scripts"])

async function collectMarkdownFiles(
  dirs: string[],
  options: CollectMarkdownOptions = {},
): Promise<string[]> {
  const entries = await collectFiles(dirs)
  return entries.filter((file) => {
    if (!file.endsWith(".md")) return false
    if (options.excludeSupportDirs && isInSupportDir(file, dirs)) return false
    return true
  })
}

async function collectFiles(dirs: string[]): Promise<string[]> {
  const files = new Set<string>()
  for (const dir of new Set(dirs)) {
    if (!(await pathExists(dir))) continue
    const info = await stat(dir)
    if (info.isFile()) {
      files.add(dir)
    } else if (info.isDirectory()) {
      const entries = await walkFiles(dir)
      for (const file of entries) files.add(file)
    }
  }
  return [...files]
}

function isInSupportDir(file: string, roots: string[]): boolean {
  for (const root of roots) {
    const relative = path.relative(root, file)
    if (relative === ".." || relative.startsWith(`..${path.sep}`) || path.isAbsolute(relative)) {
      continue
    }
    const parts = relative.split(path.sep)
    if (parts.some((part) => SUPPORT_DIR_NAMES.has(part))) return true
  }
  return false
}

function mergeHooks(hooksList: ClaudeHooks[]): ClaudeHooks {
  const merged: ClaudeHooks = { hooks: {} }
  for (const hooks of hooksList) {
    // An empty hooks array loaded as no events before this check, so it stays accepted.
    if (Array.isArray(hooks?.hooks) && hooks.hooks.length === 0) continue
    if (typeof hooks?.hooks !== "object" || hooks.hooks === null || Array.isArray(hooks.hooks)) {
      throw new Error("Invalid hooks config: expected an object with a hooks object")
    }
    for (const [event, matchers] of Object.entries(hooks.hooks)) {
      if (!Array.isArray(matchers)) throw new Error(`Invalid hooks config for ${event}: expected an array`)
      if (!Object.hasOwn(merged.hooks, event)) {
        setOwn(merged.hooks, event, [])
      }
      merged.hooks[event].push(...matchers)
    }
  }
  return merged
}

async function loadMcpPaths(
  root: string,
  realRoot: string,
  value: string | string[],
): Promise<Record<string, ClaudeMcpServer>[]> {
  const configs: Record<string, ClaudeMcpServer>[] = []
  for (const entry of toPathList(value)) {
    const resolved = resolveWithinRoot(root, entry, "mcpServers path")
    if (await requireContained(realRoot, resolved, "mcpServers path")) {
      configs.push(await readMcpConfig(resolved))
    }
  }
  return configs
}

async function readMcpConfig(filePath: string): Promise<Record<string, ClaudeMcpServer>> {
  const config = await readJson<Record<string, ClaudeMcpServer | Record<string, ClaudeMcpServer>>>(filePath)
  const wrapped = config.mcpServers
  // Accept both file formats without mistaking a server named "mcpServers" for a wrapper.
  if (wrapped && typeof wrapped === "object" && !Array.isArray(wrapped)
    && typeof wrapped.command !== "string" && typeof wrapped.url !== "string") {
    return wrapped as Record<string, ClaudeMcpServer>
  }
  return config as Record<string, ClaudeMcpServer>
}

function mergeMcpConfigs(configs: Record<string, ClaudeMcpServer>[]): Record<string, ClaudeMcpServer> {
  return configs.reduce((acc, config) => ({ ...acc, ...config }), {})
}

function resolveWithinRoot(root: string, entry: string, label: string): string {
  const resolvedRoot = path.resolve(root)
  const resolvedPath = path.resolve(root, entry)
  if (resolvedPath === resolvedRoot || resolvedPath.startsWith(resolvedRoot + path.sep)) {
    return resolvedPath
  }
  throw new Error(`Invalid ${label}: ${entry}. Paths must stay within the plugin root.`)
}

// Lexical checks miss symlinks, so existing paths must also resolve inside the real plugin root.
async function requireContained(realRoot: string, candidate: string, label: string): Promise<string | null> {
  if (!(await lstatIfExists(candidate))) return null
  let resolved: string
  try {
    resolved = await realpath(candidate)
  } catch (err) {
    if ((err as NodeJS.ErrnoException).code === "ENOENT") return null
    throw err
  }
  if (!isWithin(realRoot, resolved)) {
    throw new Error(`Invalid ${label}: ${candidate} resolves outside the plugin root`)
  }
  return candidate
}

function componentName(value: unknown, fallback: string, kind: string, file: string): string {
  const name = value ?? fallback
  if (!isValidSkillName(name)) {
    throw new Error(`Invalid ${kind} name ${JSON.stringify(name)} in ${file}`)
  }
  return name
}
