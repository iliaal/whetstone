import path from "path"
import os from "os"
import fs from "fs/promises"
import type { ClaudeSkill, ClaudeMcpServer } from "../types/claude"
import { pathExists } from "../utils/files"

export interface ClaudeHomeConfig {
  skills: ClaudeSkill[]
  mcpServers: Record<string, ClaudeMcpServer>
}

export async function loadClaudeHome(claudeHome?: string): Promise<ClaudeHomeConfig> {
  const home = path.resolve(claudeHome ?? path.join(os.homedir(), ".claude"))

  const [skills, settingsServers, userServers] = await Promise.all([
    loadPersonalSkills(path.join(home, "skills")),
    loadMcpServers(path.join(home, "settings.json")),
    loadUserMcpServers(home),
  ])

  // Claude Code ignores mcpServers in settings.json, but earlier versions of sync read only that
  // file, so its servers are kept. A user server with the same name wins.
  return { skills, mcpServers: { ...settingsServers, ...userServers } }
}

// `claude mcp add --scope user` writes to ~/.claude.json, beside the default home, or to
// .claude.json inside the directory CLAUDE_CONFIG_DIR names. If the home still has an old
// .config.json, Claude Code uses that file instead.
async function loadUserMcpServers(home: string): Promise<Record<string, ClaudeMcpServer>> {
  const legacyConfig = path.join(home, ".config.json")
  if (await pathExists(legacyConfig)) return loadMcpServers(legacyConfig)

  const configDir = process.env.CLAUDE_CONFIG_DIR
  const usesDefaultHome = home === path.join(os.homedir(), ".claude")
    && !(configDir && path.resolve(configDir) === home)
  return loadMcpServers(path.join(usesDefaultHome ? os.homedir() : home, ".claude.json"))
}

async function loadPersonalSkills(skillsDir: string): Promise<ClaudeSkill[]> {
  try {
    const entries = await fs.readdir(skillsDir, { withFileTypes: true })
    const skills: ClaudeSkill[] = []

    for (const entry of entries) {
      if (!entry.isDirectory() && !entry.isSymbolicLink()) continue

      const entryPath = path.join(skillsDir, entry.name)
      const skillPath = path.join(entryPath, "SKILL.md")

      try {
        await fs.access(skillPath)
        const sourceDir = entry.isSymbolicLink()
          ? await fs.realpath(entryPath)
          : entryPath
        skills.push({
          name: entry.name,
          sourceDir,
          skillPath,
        })
      } catch {
        // No SKILL.md, skip
      }
    }
    return skills
  } catch {
    return [] // Directory doesn't exist
  }
}

async function loadMcpServers(configPath: string): Promise<Record<string, ClaudeMcpServer>> {
  let servers: unknown
  try {
    const config = JSON.parse(await fs.readFile(configPath, "utf-8")) as { mcpServers?: unknown }
    servers = config.mcpServers ?? {}
  } catch (error) {
    // Only an absent optional file means there are no MCP servers.
    if ((error as NodeJS.ErrnoException).code === "ENOENT") return {}
    throw error
  }
  // Merging would turn an array or a string into servers named "0", "1" and so on.
  if (typeof servers !== "object" || Array.isArray(servers)) {
    throw new Error(`Invalid Claude mcpServers config in ${configPath}: expected an object`)
  }
  return servers as Record<string, ClaudeMcpServer>
}
