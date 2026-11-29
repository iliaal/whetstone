import { mkdtemp, mkdir, readFile, readdir, rm, writeFile } from "fs/promises"
import os from "os"
import path from "path"
import { afterEach, expect, test } from "bun:test"

const roots: string[] = []
afterEach(async () => {
  await Promise.all(roots.splice(0).map((root) => rm(root, { recursive: true, force: true })))
})

async function run(command: string, agentMode: string) {
  const root = await mkdtemp(path.join(os.tmpdir(), "whetstone-agent-mode-"))
  roots.push(root)
  const plugin = path.join(root, "plugin")
  await mkdir(path.join(plugin, ".claude-plugin"), { recursive: true })
  await writeFile(path.join(plugin, ".claude-plugin/plugin.json"), JSON.stringify({ name: "demo", version: "1.0.0" }))
  await mkdir(path.join(plugin, "agents"), { recursive: true })
  await writeFile(path.join(plugin, "agents/helper.md"), "---\nname: helper\ndescription: Helps\n---\n\nHelp.\n")
  const output = path.join(root, "output")
  const proc = Bun.spawn([
    process.execPath, "run", path.join(import.meta.dir, "../index.ts"), command, plugin,
    "--to", "opencode", "--output", output, `--agentMode=${agentMode}`,
  ], { cwd: root, env: { ...process.env, HOME: path.join(root, "home") }, stdout: "pipe", stderr: "pipe" })
  const [stderr, exitCode] = await Promise.all([new Response(proc.stderr).text(), proc.exited])
  return { output, stderr, exitCode }
}

for (const command of ["convert", "install"]) {
  for (const mode of ["primary", "subagent"]) {
    test(`${command} writes agents with --agentMode=${mode}`, async () => {
      const { output, exitCode } = await run(command, mode)
      expect(exitCode).toBe(0)
      const agent = await readFile(path.join(output, ".opencode/agents/helper.md"), "utf8")
      expect(agent).toMatch(new RegExp(`^mode: '?${mode}'?$`, "m"))
    })
  }

  for (const mode of ["Primary", "primary ", "sub-agent", ""]) {
    test(`${command} rejects --agentMode=${JSON.stringify(mode)} before writing`, async () => {
      const { output, stderr, exitCode } = await run(command, mode)
      expect(exitCode).not.toBe(0)
      expect(stderr).toContain(`Unknown agent mode: ${mode}`)
      expect(await readdir(output).catch(() => null)).toBeNull()
    })
  }
}
