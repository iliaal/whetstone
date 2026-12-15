import { afterEach, expect, spyOn, test } from "bun:test"
import { mkdir, mkdtemp, readdir, readFile, rm, stat, symlink, writeFile } from "fs/promises"
import os from "os"
import path from "path"
import { backupFile, copyDir } from "./files"

const roots: string[] = []
const timestamp = "2026-10-12T14:00:00.000Z"

afterEach(async () => {
  await Promise.all(roots.splice(0).map((root) => rm(root, { recursive: true, force: true })))
})

async function sourceFile(): Promise<string> {
  const root = await mkdtemp(path.join(os.tmpdir(), "whetstone-backup-"))
  roots.push(root)
  const source = path.join(root, "config.json")
  await writeFile(source, "current contents")
  return source
}

test("backupFile preserves successive snapshots taken in the same millisecond", async () => {
  const source = await sourceFile()
  const clock = spyOn(Date.prototype, "toISOString").mockReturnValue(timestamp)
  try {
    const first = await backupFile(source)
    await writeFile(source, "updated contents")
    const second = await backupFile(source)
    expect(first).toBe(`${source}.bak.2026-10-12T14-00-00-000Z`)
    expect(second).not.toBe(first)
    expect(await readFile(first!, "utf8")).toBe("current contents")
    expect(await readFile(second!, "utf8")).toBe("updated contents")
    expect((await stat(first!)).mode & 0o777).toBe(0o600)
    expect((await stat(second!)).mode & 0o777).toBe(0o600)
  } finally {
    clock.mockRestore()
  }
})

test("backupFile exclusively creates distinct concurrent backups at a fixed timestamp", async () => {
  const source = await sourceFile()
  const clock = spyOn(Date.prototype, "toISOString").mockReturnValue(timestamp)
  try {
    const results = await Promise.allSettled(Array.from({ length: 20 }, () => backupFile(source)))
    expect(results.every((result) => result.status === "fulfilled")).toBe(true)
    const backups = results.map((result) => (result as PromiseFulfilledResult<string>).value)
    expect(new Set(backups).size).toBe(20)
    for (const backup of backups) {
      expect(await readFile(backup, "utf8")).toBe("current contents")
      expect((await stat(backup)).mode & 0o777).toBe(0o600)
    }
  } finally {
    clock.mockRestore()
  }
})

async function nestedSource(): Promise<{ root: string; source: string }> {
  const root = await mkdtemp(path.join(os.tmpdir(), "whetstone-copy-"))
  roots.push(root)
  const source = path.join(root, "source")
  await mkdir(path.join(source, "a", "b", "c"), { recursive: true })
  await writeFile(path.join(source, "top.md"), "top\n")
  await writeFile(path.join(source, "a", "b", "c", "deep.md"), "deep\n")
  return { root, source }
}

test("copyDir creates and refills nested directories", async () => {
  const { root, source } = await nestedSource()
  const target = path.join(root, "out", "skills", "demo")
  await copyDir(source, target, { root: path.join(root, "out") })
  await writeFile(path.join(target, "a", "b", "c", "deep.md"), "stale\n")
  await copyDir(source, target, { root: path.join(root, "out") })
  expect(await readFile(path.join(target, "top.md"), "utf8")).toBe("top\n")
  expect(await readFile(path.join(target, "a", "b", "c", "deep.md"), "utf8")).toBe("deep\n")
})

for (const [label, depth] of [["first", ["a"]], ["innermost", ["a", "b", "c"]]] as const) {
  test(`copyDir refuses a symlinked ${label} nested directory in the destination`, async () => {
    const { root, source } = await nestedSource()
    const outside = path.join(root, "outside")
    await mkdir(outside)
    const target = path.join(root, "out", "demo")
    await mkdir(path.join(target, ...depth.slice(0, -1)), { recursive: true })
    await symlink(outside, path.join(target, ...depth))
    await expect(copyDir(source, target, { root: path.join(root, "out") }))
      .rejects.toThrow("Refusing to write through symlink")
    expect(await readdir(outside)).toEqual([])
  })
}

test("copyDir refuses a nested destination entry that is not a directory", async () => {
  const { root, source } = await nestedSource()
  const target = path.join(root, "out", "demo")
  await mkdir(path.join(target, "a"), { recursive: true })
  await writeFile(path.join(target, "a", "b"), "file\n")
  await expect(copyDir(source, target, { root: path.join(root, "out") }))
    .rejects.toThrow(`Refusing to write into ${path.join(target, "a", "b")}: not a directory`)
  expect(await readFile(path.join(target, "a", "b"), "utf8")).toBe("file\n")
})
