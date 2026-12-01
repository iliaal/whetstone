import { mkdtemp, mkdir, rm, writeFile } from "fs/promises"
import os from "os"
import path from "path"
import { afterEach, expect, test } from "bun:test"

const roots: string[] = []
afterEach(async () => {
  await Promise.all(roots.splice(0).map((root) => rm(root, { recursive: true, force: true })))
})

const remote = (headers: Record<string, string>) => ({ type: "http", url: "https://mcp.invalid/mcp", headers })
const cases: { name: string; target: string; server: Record<string, unknown>; warns: boolean }[] = [
  { name: "Authorization header", target: "opencode", server: remote({ Authorization: "Bearer fixture" }), warns: true },
  { name: "API key header", target: "opencode", server: remote({ "X-Api-Key": "fixture" }), warns: true },
  { name: "plain header", target: "opencode", server: remote({ "X-Test": "demo" }), warns: false },
  { name: "Authorization header on a command server", target: "opencode", server: { command: "node", headers: { Authorization: "Bearer fixture" } }, warns: false },
  { name: "Authorization header on a remote server for codex", target: "codex", server: remote({ Authorization: "Bearer fixture" }), warns: false },
  { name: "token env var", target: "codex", server: { command: "node", env: { API_TOKEN: "fixture" } }, warns: true },
]

for (const { name, target, server, warns } of cases) {
  test(`${target} sync ${warns ? "warns" : "does not warn"} about secrets for ${name}`, async () => {
    const home = await mkdtemp(path.join(os.tmpdir(), "whetstone-sync-secrets-"))
    roots.push(home)
    await mkdir(path.join(home, ".claude"))
    await writeFile(path.join(home, ".claude/settings.json"), JSON.stringify({ mcpServers: { demo: server } }))
    const proc = Bun.spawn([process.execPath, "run", path.join(import.meta.dir, "../index.ts"), "sync", "--target", target], {
      env: { ...process.env, HOME: home }, stdout: "pipe", stderr: "pipe",
    })
    const [stderr, exitCode] = await Promise.all([new Response(proc.stderr).text(), proc.exited])
    expect(exitCode).toBe(0)
    expect(stderr.includes("may include secrets")).toBe(warns)
  })
}
