import { mkdtemp, mkdir, readFile, readdir, readlink, rm, symlink, writeFile } from "fs/promises"
import os from "os"
import path from "path"
import { afterEach, expect, test } from "bun:test"

const roots: string[] = []
afterEach(async () => {
  await Promise.all(roots.splice(0).map((root) => rm(root, { recursive: true, force: true })))
})

for (const target of ["codex", "opencode"]) {
  for (const failure of ["invalid JSON", "settings directory"]) {
    test(`${target} sync preserves existing output when Claude has ${failure}`, async () => {
      const home = await mkdtemp(path.join(os.tmpdir(), "whetstone-sync-cli-"))
      roots.push(home)
      const claudeHome = path.join(home, ".claude")
      await mkdir(claudeHome)
      const settings = path.join(claudeHome, "settings.json")
      await writeFile(settings, JSON.stringify({ mcpServers: { demo: { command: "node", args: ["server.js"] } } }))
      const run = async () => {
        const proc = Bun.spawn([process.execPath, "run", path.join(import.meta.dir, "../index.ts"), "sync", "--target", target], {
          env: { ...process.env, HOME: home }, stdout: "pipe", stderr: "pipe",
        })
        const [stdout, stderr, exitCode] = await Promise.all([
          new Response(proc.stdout).text(), new Response(proc.stderr).text(), proc.exited,
        ])
        return { stdout, stderr, exitCode }
      }
      expect((await run()).exitCode).toBe(0)
      const output = target === "codex" ? path.join(home, ".codex") : path.join(home, ".config/opencode")
      const configPath = path.join(output, target === "codex" ? "config.toml" : "opencode.json")
      const original = await readFile(configPath, "utf8")
      expect(original).toContain("demo")
      const originalEntries = await readdir(output)
      const skill = path.join(claudeHome, "skills/new-skill")
      await mkdir(skill, { recursive: true })
      await writeFile(path.join(skill, "SKILL.md"), "# New skill\n")
      if (failure === "invalid JSON") {
        await writeFile(settings, '{"mcpServers":')
      } else {
        await rm(settings)
        await mkdir(settings)
      }

      const result = await run()
      expect(result.exitCode).not.toBe(0)
      expect(result.stderr).not.toBe("")
      expect(result.stdout).not.toContain("Done. Synced")
      expect(await readFile(configPath, "utf8")).toBe(original)
      expect(await readdir(output)).toEqual(originalEntries)
      expect(await readdir(path.join(output, "skills"))).toEqual([])
    })
  }
}

// Codex sync already skips non-object server entries; a null entry must not crash either target.
for (const target of ["codex", "opencode"]) {
  test(`${target} sync skips a null MCP server entry`, async () => {
    const home = await mkdtemp(path.join(os.tmpdir(), "whetstone-sync-null-"))
    roots.push(home)
    await mkdir(path.join(home, ".claude"))
    await writeFile(path.join(home, ".claude/settings.json"), JSON.stringify({
      mcpServers: { broken: null, demo: { command: "node", env: { API_TOKEN: "fixture" } } },
    }))
    const proc = Bun.spawn([process.execPath, "run", path.join(import.meta.dir, "../index.ts"), "sync", "--target", target], {
      env: { ...process.env, HOME: home }, stdout: "pipe", stderr: "pipe",
    })
    const [stderr, exitCode] = await Promise.all([new Response(proc.stderr).text(), proc.exited])
    expect(stderr).not.toContain("destructure")
    expect(exitCode).toBe(0)
    expect(stderr).toContain("may include secrets")
    const configPath = target === "codex" ? path.join(home, ".codex/config.toml") : path.join(home, ".config/opencode/opencode.json")
    const config = await readFile(configPath, "utf8")
    expect(config).toContain("demo")
    expect(config).not.toContain("broken")
  })
}

// A rejected MCP update must not leave the skill half of an OpenCode sync applied.
for (const failure of ["invalid JSON", "config directory", "config symlink", "null config", "invalid nested args"]) {
  test(`OpenCode sync preserves skill links when MCP preflight fails: ${failure}`, async () => {
    const home = await mkdtemp(path.join(os.tmpdir(), "whetstone-sync-target-"))
    roots.push(home)
    const claudeHome = path.join(home, ".claude")
    const output = path.join(home, ".config/opencode")
    const oldSkill = path.join(home, "existing-skill")
    const newSkill = path.join(claudeHome, "skills/demo")
    const extraSkill = path.join(claudeHome, "skills/new")
    for (const dir of [oldSkill, newSkill, extraSkill, path.join(output, "skills")]) {
      await mkdir(dir, { recursive: true })
    }
    await writeFile(path.join(oldSkill, "SKILL.md"), "# Existing\n")
    await writeFile(path.join(newSkill, "SKILL.md"), "# Updated\n")
    await writeFile(path.join(extraSkill, "SKILL.md"), "# New\n")
    const existingLink = path.join(output, "skills/demo")
    await symlink(oldSkill, existingLink)
    const config = path.join(output, "opencode.json")
    const external = path.join(home, "untouched.json")
    const original = '{"theme":"original","mcp":{"existing":{"type":"local","command":["old"]}}}'
    await writeFile(external, original)
    if (failure === "config directory") await mkdir(config)
    else if (failure === "config symlink") await symlink(external, config)
    else await writeFile(config, failure === "invalid JSON" ? '{"mcp":' : failure === "null config" ? "null" : original)
    const settings = path.join(claudeHome, "settings.json")
    await writeFile(settings, JSON.stringify({
      mcpServers: { demo: { command: "node", args: failure === "invalid nested args" ? { invalid: true } : ["demo.js"] } },
    }))
    const run = async () => {
      const proc = Bun.spawn([process.execPath, "run", path.join(import.meta.dir, "../index.ts"), "sync", "--target", "opencode"], {
        env: { ...process.env, HOME: home }, stdout: "pipe", stderr: "pipe",
      })
      const [stdout, stderr, exitCode] = await Promise.all([
        new Response(proc.stdout).text(), new Response(proc.stderr).text(), proc.exited,
      ])
      return { stdout, stderr, exitCode }
    }

    const result = await run()
    expect(result.exitCode).not.toBe(0)
    expect(result.stderr).not.toBe("")
    expect(result.stdout).not.toContain("Done. Synced")
    expect(await readlink(existingLink)).toBe(oldSkill)
    expect(await readdir(path.join(output, "skills"))).toEqual(["demo"])
    expect(await readFile(external, "utf8")).toBe(original)
    if (failure === "config directory") expect(await readdir(config)).toEqual([])
    else if (failure === "config symlink") expect(await readlink(config)).toBe(external)
    else expect(await readFile(config, "utf8")).toBe(
      failure === "invalid JSON" ? '{"mcp":' : failure === "null config" ? "null" : original,
    )

    // Correct only the refused input, then the same CLI must really publish both halves.
    await rm(config, { recursive: true })
    await writeFile(config, original)
    await writeFile(settings, JSON.stringify({ mcpServers: { demo: { command: "node", args: ["demo.js"] } } }))
    expect((await run()).exitCode).toBe(0)
    expect(await readlink(existingLink)).toBe(newSkill)
    expect(await readlink(path.join(output, "skills/new"))).toBe(extraSkill)
    expect(JSON.parse(await readFile(config, "utf8"))).toEqual({
      theme: "original",
      mcp: {
        existing: { type: "local", command: ["old"] },
        demo: { type: "local", command: ["node", "demo.js"], enabled: true },
      },
    })
  })
}

// A skill-only sync has never read or rewritten the target MCP file.
test("OpenCode skill-only sync leaves invalid target JSON alone", async () => {
  const home = await mkdtemp(path.join(os.tmpdir(), "whetstone-sync-skills-"))
  roots.push(home)
  const skill = path.join(home, ".claude/skills/demo")
  const output = path.join(home, ".config/opencode")
  await mkdir(skill, { recursive: true })
  await mkdir(output, { recursive: true })
  await writeFile(path.join(skill, "SKILL.md"), "# Demo\n")
  const config = path.join(output, "opencode.json")
  await writeFile(config, '{"mcp":')
  const proc = Bun.spawn([process.execPath, "run", path.join(import.meta.dir, "../index.ts"), "sync", "--target", "opencode"], {
    env: { ...process.env, HOME: home }, stdout: "pipe", stderr: "pipe",
  })
  const [stdout, stderr, exitCode] = await Promise.all([
    new Response(proc.stdout).text(), new Response(proc.stderr).text(), proc.exited,
  ])
  expect(exitCode).toBe(0)
  expect(stderr).toBe("")
  expect(stdout).toContain("Done. Synced")
  expect(await readlink(path.join(output, "skills/demo"))).toBe(skill)
  expect(await readFile(config, "utf8")).toBe('{"mcp":')
})
