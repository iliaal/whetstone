import { expect, spyOn, test } from "bun:test"
import { convertClaudeToOpenCode } from "./claude-to-opencode"
import { parseFrontmatter } from "../utils/frontmatter"

function convertedModels(model: string | undefined) {
  const warning = spyOn(console, "warn").mockImplementation(() => {})
  try {
    const component = { name: "demo", body: "Body.", model }
    const bundle = convertClaudeToOpenCode({
      root: "/unused", manifest: { name: "demo", version: "1.0.0" }, skills: [],
      agents: [{ ...component, sourcePath: "/unused/agents/demo.md" }],
      commands: [{ ...component, sourcePath: "/unused/commands/demo.md" }],
    }, { agentMode: "subagent", inferTemperature: false, permissions: "none" })
    const models = [...bundle.agents, ...bundle.commandFiles].map((file) => parseFrontmatter(file.content).data.model)
    expect(models).toHaveLength(2)
    expect(models[0]).toBe(models[1])
    return { model: models[0], warnings: warning.mock.calls.length }
  } finally {
    warning.mockRestore()
  }
}

// OpenCode 1.19.6 lists every model in the second column.
test.each([
  ["haiku", "anthropic/claude-haiku-5-5"],
  ["sonnet", "anthropic/claude-sonnet-5-5"],
  ["opus", "anthropic/claude-opus-5-5"],
  ["fable", "anthropic/claude-fable-5-2"],
  ["best", "anthropic/claude-opus-5-5"],
  ["opusplan", "anthropic/claude-sonnet-5-5"],
  ["Sonnet", "anthropic/claude-sonnet-5-5"],
  [" sonnet ", "anthropic/claude-sonnet-5-5"],
  ["sonnet[1m]", "anthropic/claude-sonnet-5-5"],
  ["opus[1M]", "anthropic/claude-opus-5-5"],
])("model alias %p becomes a model OpenCode lists", (alias, expected) => {
  expect(convertedModels(alias)).toEqual({ model: expected, warnings: 2 })
})

test.each([
  [undefined, undefined],
  ["", undefined],
  ["inherit", undefined],
  ["Inherit", undefined],
  ["claude-opus-4-8", "anthropic/claude-opus-4-8"],
  ["claude-sonnet-4-6[1m]", "anthropic/claude-sonnet-4-6"],
  ["gpt-5", "openai/gpt-5"],
  ["o3-mini", "openai/o3-mini"],
  ["gemini-3-pro", "google/gemini-3-pro"],
  ["openrouter/Vendor/Model[1m]", "openrouter/Vendor/Model[1m]"],
  ["sonnet-custom", "anthropic/sonnet-custom"],
  ["demo[1m]-x", "anthropic/demo[1m]-x"],
  ["constructor", "anthropic/constructor"],
])("model %p converts without an alias", (model, expected) => {
  expect(convertedModels(model)).toEqual({ model: expected, warnings: 0 })
})
