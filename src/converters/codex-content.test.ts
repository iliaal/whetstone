import { expect, test } from "bun:test"
import { convertClaudeToCodex } from "./claude-to-codex"
import type { ClaudePlugin } from "../types/claude"
import { parseFrontmatter } from "../utils/frontmatter"

const options = { agentMode: "subagent" as const, inferTemperature: false, permissions: "none" as const }

function convertedBodies(body: string, extraCommands: ClaudePlugin["commands"] = []): string[] {
  const plugin: ClaudePlugin = {
    root: "/unused", manifest: { name: "demo", version: "1.0.0" }, skills: [],
    agents: [{ name: "helper", body, sourcePath: "/unused/helper.md" }],
    commands: [{ name: "review", body, sourcePath: "/unused/review.md" }, ...extraCommands],
  }
  const bundle = convertClaudeToCodex(plugin, options)
  return [...bundle.generatedSkills, ...bundle.prompts]
    .filter((item) => item.name === "helper" || item.name === "review")
    .map((item) => parseFrontmatter(item.content).body)
}

test("Codex preserves email addresses containing agent role names", () => {
  const addresses = [
    "ops@release-agent.example.com", "first.last@code-reviewer.example.com",
    "build+ci@repo-researcher.example.com", "on-call@risk-analyst.example.com",
    "a_b@db-specialist.example.com", "user!tag@data-oracle.example.com",
    "user%tag@code-sentinel.example.com", "user/tag@repo-guardian.example.com",
    "user=tag@plan-strategist.example.com",
    "star*@release-agent.example.com", '"quoted user"@release-agent.example.com',
    "ops@release-agent", "name@code-reviewer", "x@code-reviewer", "a@code-reviewer.example",
    "<ops@release-agent.example.com>", "[email](mailto:ops@release-agent.example.com)",
    "`ops@release-agent.example.com`",
  ]
  for (const address of addresses) {
    for (const body of convertedBodies(`Contact ${address} for details.`)) {
      expect(body).toContain(`Contact ${address} for details.`)
    }
  }
})

test("Codex still converts standalone agent references in prose and Markdown", () => {
  for (const [source, expected] of [
    ["@code-reviewer", "$code-reviewer skill"],
    ["Ask @code-reviewer.", "Ask $code-reviewer skill."],
    ["(@code-reviewer)", "($code-reviewer skill)"],
    ["`@code-reviewer`", "`$code-reviewer skill`"],
    ["**@code-reviewer**", "**$code-reviewer skill**"],
    ["_@code-reviewer_", "_$code-reviewer skill_"],
    ["__@code-reviewer__", "__$code-reviewer skill__"],
  ]) {
    for (const body of convertedBodies(source)) expect(body).toContain(expected)
  }
})


test("Codex preserves long uninterrupted text beside agent references", () => {
  const text = "x".repeat(100_000)
  for (const body of convertedBodies(`${text} @code-reviewer`)) {
    expect(body).toContain(`${text} $code-reviewer skill`)
  }
}, 1000)

test("Codex leaves URLs, paths and file names that contain a slash alone", () => {
  const unchanged = [
    "https://www.w3.org/WAI/WCAG22/", "http://localhost:5000/login", "https://figma.com/file/abc",
    "${TMPDIR:-/tmp}/review.XXXXXXXX", "$OUT/report", "~/notes", "[capture-dir]/screenshots",
    "x>/notes", "(group)/item", "./notes.md", "../notes.md", "**/CLAUDE.md",
    "**/node_modules", "_/x", "`/README.md`", "(/docs.md)", "a-/b", "x:/y", "a/b",
  ]
  for (const text of unchanged) {
    for (const body of convertedBodies(`See ${text} here.`)) expect(body).toContain(`See ${text} here.`)
  }
})

function commands(...names: string[]): ClaudePlugin["commands"] {
  return names.map((name) => ({ name, body: "Stub.", sourcePath: `/unused/${name}.md` }))
}

test("Codex converts slash commands at the start of a word", () => {
  const known = commands("ia-review", "ia-work", "ns:cmd")
  for (const [source, expected] of [
    ["/ia-review now", "/prompts:ia-review now"],
    ["Run /ia-review.", "Run /prompts:ia-review."],
    ["Run /ia-review, then", "Run /prompts:ia-review, then"],
    ["(/ia-review)", "(/prompts:ia-review)"],
    ["[/ia-review]", "[/prompts:ia-review]"],
    ["`/ia-review`", "`/prompts:ia-review`"],
    ['"/ia-review"', '"/prompts:ia-review"'],
    ["'/ia-review'", "'/prompts:ia-review'"],
    ["Use /ns:cmd here", "Use /prompts:ns-cmd here"],
    ["line\n/ia-work", "line\n/prompts:ia-work"],
  ]) {
    for (const body of convertedBodies(source, known)) expect(body).toContain(expected)
  }
})

test("Codex leaves slash words that name no converted command alone", () => {
  const known = [...commands("ia-review"), { name: "ia-setup", disableModelInvocation: true, body: "Stub.", sourcePath: "/unused/ia-setup.md" }]
  for (const text of ["`/users`", "`/metrics`", "| `/dashboard` |", "Open /checkout now", "Run /ia-setup.", "Run /ia-work."]) {
    for (const body of convertedBodies(`See ${text} here.`, known)) expect(body).toContain(`See ${text} here.`)
  }
})

test("Codex points a slash command at that command's own prompt when names collide", () => {
  const known = commands("a", "a", "a-2")
  const prompts = convertClaudeToCodex(
    { root: "/unused", manifest: { name: "demo", version: "1.0.0" }, skills: [], agents: [], commands: known },
    options,
  ).prompts.map((prompt) => prompt.name)
  expect(prompts).toEqual(["a", "a-2", "a-2-2"])
  for (const body of convertedBodies("Run /a then /a-2.", known)) {
    expect(body).toContain("Run /prompts:a then /prompts:a-2-2.")
  }
})

test("Codex resolves a slash command by its own name when normalized names collide", () => {
  for (const known of [commands("foo:bar", "foo-bar"), commands("foo-bar", "foo:bar")]) {
    const plugin: ClaudePlugin = { root: "/unused", manifest: { name: "demo", version: "1.0.0" }, skills: [], agents: [], commands: known }
    const byCommand = new Map(convertClaudeToCodex(plugin, options).prompts.map((prompt, i) => [known[i].name, prompt.name]))
    expect([...byCommand.values()].sort()).toEqual(["foo-bar", "foo-bar-2"])
    for (const body of convertedBodies("Run /foo:bar then /foo-bar.", known)) {
      expect(body).toContain(`Run /prompts:${byCommand.get("foo:bar")} then /prompts:${byCommand.get("foo-bar")}.`)
    }
  }
  const dropped = [{ name: "foo:bar", disableModelInvocation: true, body: "Stub.", sourcePath: "/unused/foo-bar.md" }, ...commands("foo-bar")]
  for (const body of convertedBodies("Run /foo:bar then /foo-bar.", dropped)) {
    expect(body).toContain("Run /foo:bar then /prompts:foo-bar.")
  }
})
