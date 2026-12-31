import { chmod, mkdir, mkdtemp, readdir, readFile, rm, stat, writeFile } from "fs/promises"
import os from "os"
import path from "path"
import { afterEach, expect, test } from "bun:test"

const roots: string[] = []
afterEach(async () => {
  await Promise.all(roots.splice(0).map((root) => rm(root, { recursive: true, force: true })))
})

const servers = (...names: string[]) => JSON.stringify({
  numStartups: 3,
  mcpServers: Object.fromEntries(names.map((name) => [name, { type: "stdio", command: name, args: [], env: {} }])),
})

async function makeHome(files: Record<string, string>): Promise<string> {
  const home = await mkdtemp(path.join(os.tmpdir(), "whetstone-sync-user-"))
  roots.push(home)
  for (const [name, content] of Object.entries(files)) {
    await mkdir(path.dirname(path.join(home, name)), { recursive: true })
    await writeFile(path.join(home, name), content)
  }
  return home
}

async function sync(home: string, target: string, args: string[] = [], configDir?: string, cwd = home) {
  const { CLAUDE_CONFIG_DIR: _inherited, ...env } = process.env
  const proc = Bun.spawn([process.execPath, "run", path.join(import.meta.dir, "../index.ts"), "sync", "--target", target, ...args], {
    env: { ...env, HOME: home, ...(configDir === undefined ? {} : { CLAUDE_CONFIG_DIR: configDir }) },
    cwd,
    stdout: "pipe",
    stderr: "pipe",
  })
  const [stdout, stderr, exitCode] = await Promise.all([
    new Response(proc.stdout).text(), new Response(proc.stderr).text(), proc.exited,
  ])
  return { stdout, stderr, exitCode }
}

async function syncedCommands(home: string, target: string): Promise<Record<string, unknown>> {
  if (target === "codex") {
    const config = Bun.TOML.parse(await readFile(path.join(home, ".codex/config.toml"), "utf8")) as { mcp_servers: Record<string, { command: string }> }
    return Object.fromEntries(Object.entries(config.mcp_servers).map(([name, server]) => [name, server.command]))
  }
  const config = JSON.parse(await readFile(path.join(home, ".config/opencode/opencode.json"), "utf8")) as { mcp: Record<string, { command: string[] }> }
  return Object.fromEntries(Object.entries(config.mcp).map(([name, server]) => [name, server.command[0]]))
}

// Each row's `reads` is the file Claude Code 2.1.358 uses for the home that sync is given.
const layouts: { name: string; files: string[]; args?: string[]; configDir?: string; cwd?: string; reads: string }[] = [
  { name: "default home", files: [".claude.json", ".claude/.claude.json"], reads: ".claude.json" },
  { name: "default home passed by path", files: [".claude.json", ".claude/.claude.json"], args: ["--claude-home", "~/.claude/"], reads: ".claude.json" },
  { name: "empty CLAUDE_CONFIG_DIR", files: [".claude.json", ".claude/.claude.json"], configDir: "", cwd: ".claude", reads: ".claude.json" },
  { name: "CLAUDE_CONFIG_DIR set to the default home", files: [".claude.json", ".claude/.claude.json"], configDir: ".claude/", reads: ".claude/.claude.json" },
  { name: "default home by path, CLAUDE_CONFIG_DIR elsewhere", files: [".claude.json", ".claude/.claude.json", "work/.claude.json"], args: ["--claude-home", "~/.claude"], configDir: "work", reads: ".claude.json" },
  { name: "another home", files: [".claude.json", "work/.claude.json"], args: ["--claude-home", "~/work"], reads: "work/.claude.json" },
  { name: "old .config.json", files: [".claude.json", ".claude/.config.json"], reads: ".claude/.config.json" },
]
for (const target of ["codex", "opencode"]) {
  for (const { name, files, args, configDir, cwd, reads } of layouts) {
    test(`${target} sync reads user MCP servers from ${reads}: ${name}`, async () => {
      const home = await makeHome(Object.fromEntries(files.map((file) => [file, servers(file)])))
      const result = await sync(home, target, args, configDir ? path.join(home, configDir) : configDir, path.join(home, cwd ?? ""))
      expect(result.stderr).toBe("")
      expect(result.exitCode).toBe(0)
      expect(result.stdout).toContain("1 MCP servers")
      expect(await syncedCommands(home, target)).toEqual({ [reads]: reads })
    })
  }

  test(`${target} sync keeps settings.json servers and prefers the user config on a shared name`, async () => {
    const home = await makeHome({
      ".claude/settings.json": JSON.stringify({ mcpServers: { shared: { command: "old" }, only: { command: "kept" } } }),
      ".claude.json": JSON.stringify({ mcpServers: { shared: { command: "new" } } }),
    })
    expect((await sync(home, target)).exitCode).toBe(0)
    expect(await syncedCommands(home, target)).toEqual({ shared: "new", only: "kept" })
  })

  for (const [name, content, message] of [
    ["malformed", '{"mcpServers":', "JSON"],
    ["array", '{"mcpServers":[{"command":"x"}]}', "expected an object"],
    ["string", '{"mcpServers":"x"}', "expected an object"],
  ]) {
    test(`${target} sync refuses a user config with ${name} MCP servers`, async () => {
      const home = await makeHome({ ".claude.json": content, ".claude/skills/demo/SKILL.md": "# Demo\n" })
      const result = await sync(home, target)
      expect(result.exitCode).not.toBe(0)
      expect(result.stderr).toContain(message)
      // Bun leaves its own cache folder here, so check only the target's output.
      expect(await readdir(home)).not.toContain(target === "codex" ? ".codex" : ".config")
    })
  }

  test(`${target} sync accepts a user config without MCP servers`, async () => {
    const home = await makeHome({ ".claude.json": '{"numStartups":3}' })
    const result = await sync(home, target)
    expect(result.exitCode).toBe(0)
    expect(result.stdout).toContain("0 MCP servers")
  })
}

test("OpenCode sync backs up opencode.json only when it changes", async () => {
  const original = '{"mcp":{"demo":{"type":"remote","url":"https://mine.invalid/mcp"}}}'
  const home = await makeHome({ ".claude.json": servers("demo"), ".config/opencode/opencode.json": original })
  const output = path.join(home, ".config/opencode")
  await chmod(path.join(output, "opencode.json"), 0o644)
  const backups = async () => (await readdir(output)).filter((name) => name.startsWith("opencode.json.bak."))

  expect((await sync(home, "opencode")).stdout).toContain("Backed up existing config to")
  const [backup] = await backups()
  expect(await readFile(path.join(output, backup), "utf8")).toBe(original)
  expect((await stat(path.join(output, backup))).mode & 0o777).toBe(0o600)
  expect(await syncedCommands(home, "opencode")).toEqual({ demo: "demo" })

  expect((await sync(home, "opencode")).stdout).not.toContain("Backed up")
  expect(await backups()).toEqual([backup])
})
