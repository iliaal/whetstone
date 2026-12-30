import fs from "fs/promises"
import path from "path"
import type { ClaudeHomeConfig } from "../parsers/claude-home"
import type { ClaudeMcpServer } from "../types/claude"
import type { OpenCodeMcpServer } from "../types/opencode"
import { assertSafeDestination, backupFile, writeText } from "../utils/files"
import { setOwn } from "../utils/own-property"
import { forceSymlink, isValidSkillName } from "../utils/symlink"

export async function syncToOpenCode(
  config: ClaudeHomeConfig,
  outputRoot: string,
): Promise<void> {
  // Match Codex sync: reject an unusable MCP config before changing skill links.
  const configPath = path.join(outputRoot, "opencode.json")
  let existingText: string | undefined
  let configText: string | undefined
  if (Object.keys(config.mcpServers).length > 0) {
    await assertSafeDestination(outputRoot, configPath)
    existingText = await readTextIfExists(configPath)
    const existing = (existingText === undefined ? {} : JSON.parse(existingText)) as Record<string, unknown>
    const mcpConfig = convertMcpForOpenCode(config.mcpServers)
    existing.mcp = { ...(existing.mcp ?? {}), ...mcpConfig }
    configText = JSON.stringify(existing, null, 2)
  }

  const skillsDir = path.join(outputRoot, "skills")
  await fs.mkdir(skillsDir, { recursive: true })

  for (const skill of config.skills) {
    if (!isValidSkillName(skill.name)) {
      console.warn(`Skipping skill with invalid name: ${skill.name}`)
      continue
    }
    const target = path.join(skillsDir, skill.name)
    await forceSymlink(skill.sourceDir, target)
  }

  if (configText !== undefined) {
    // A synced server replaces an OpenCode server of the same name, so keep the old file.
    const backupPath = configText === existingText ? null : await backupFile(configPath)
    if (backupPath) console.log(`Backed up existing config to ${backupPath}`)
    await writeText(configPath, configText, { root: outputRoot, mode: 0o600 })
  }
}

async function readTextIfExists(filePath: string): Promise<string | undefined> {
  try {
    return await fs.readFile(filePath, "utf-8")
  } catch (err) {
    if ((err as NodeJS.ErrnoException).code === "ENOENT") return undefined
    throw err
  }
}

function convertMcpForOpenCode(
  servers: Record<string, ClaudeMcpServer>,
): Record<string, OpenCodeMcpServer> {
  const result: Record<string, OpenCodeMcpServer> = {}

  for (const [name, server] of Object.entries(servers)) {
    if (server?.command) {
      setOwn(result, name, {
        type: "local",
        command: [server.command, ...(server.args ?? [])],
        environment: server.env,
        enabled: true,
      })
      continue
    }

    if (server?.url) {
      setOwn(result, name, {
        type: "remote",
        url: server.url,
        headers: server.headers,
        enabled: true,
      })
    }
  }

  return result
}
