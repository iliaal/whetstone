import { mkdtemp, mkdir, readdir, rm, writeFile } from "fs/promises"
import os from "os"
import path from "path"
import { afterEach, expect, test } from "bun:test"

const roots: string[] = []
afterEach(async () => {
  await Promise.all(roots.splice(0).map((root) => rm(root, { recursive: true, force: true })))
})

async function run(command: string, extra: string[]) {
  const root = await mkdtemp(path.join(os.tmpdir(), "whetstone-target-lookup-"))
  roots.push(root)
  const plugin = path.join(root, "plugin")
  await mkdir(path.join(plugin, ".claude-plugin"), { recursive: true })
  await writeFile(path.join(plugin, ".claude-plugin/plugin.json"), JSON.stringify({ name: "demo", version: "1.0.0" }))
  const output = path.join(root, "output")
  const proc = Bun.spawn([
    process.execPath, "run", path.join(import.meta.dir, "../index.ts"), command, plugin, "--output", output, ...extra,
  ], { cwd: root, env: { ...process.env, HOME: path.join(root, "home") }, stdout: "pipe", stderr: "pipe" })
  const [stderr, exitCode] = await Promise.all([new Response(proc.stderr).text(), proc.exited])
  return { output, stderr, exitCode }
}

// Object.prototype members must not pass as registered targets.
const inherited = ["constructor", "toString", "__proto__"]

for (const command of ["convert", "install"]) {
  for (const name of inherited) {
    test(`${command} --to ${name} is an unknown target`, async () => {
      const { output, stderr, exitCode } = await run(command, ["--to", name])
      expect(exitCode).not.toBe(0)
      expect(stderr).toContain(`Unknown target: ${name}`)
      expect(stderr).not.toContain("not implemented")
      expect(await readdir(output).catch(() => null)).toBeNull()
    })

    test(`${command} --also ${name} skips it as unknown`, async () => {
      const { stderr, exitCode } = await run(command, ["--to", "opencode", "--also", name])
      expect(exitCode).toBe(0)
      expect(stderr).toContain(`Skipping unknown target: ${name}`)
      expect(stderr).not.toContain("not implemented")
    })
  }
}
