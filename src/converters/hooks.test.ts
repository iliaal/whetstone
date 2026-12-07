import { expect, spyOn, test } from "bun:test"
import { convertClaudeToCodex } from "./claude-to-codex"
import { convertClaudeToOpenCode } from "./claude-to-opencode"
import type { ClaudeHooks, ClaudePlugin } from "../types/claude"

const options = {
  agentMode: "subagent" as const,
  inferTemperature: false,
  permissions: "none" as const,
}

function pluginWithHooks(hooks: ClaudeHooks, name = "demo"): ClaudePlugin {
  return {
    root: "/unused", manifest: { name, version: "1.0.0" },
    agents: [], commands: [], skills: [], hooks,
  }
}

test("OpenCode skips SubagentStart visibly while preserving both supported hook events", () => {
  const pre = { hooks: [{ type: "command" as const, command: "echo pre-marker" }] }
  const post = { hooks: [{ type: "command" as const, command: "echo post-marker" }] }
  const hooks = { hooks: {
    PreToolUse: [pre], PostToolUse: [post],
    SubagentStart: [{ hooks: [{ type: "command" as const, command: "echo start-marker" }] }],
  } }
  const warning = spyOn(console, "warn").mockImplementation(() => {})
  try {
    const bundle = convertClaudeToOpenCode(pluginWithHooks(hooks), options)
    expect(bundle.plugins[0].content).toContain(JSON.stringify({ hooks: { PreToolUse: [pre], PostToolUse: [post] } }))
    expect(bundle.plugins[0].content).not.toContain("start-marker")
    expect(warning).toHaveBeenCalledWith(expect.stringContaining("skipping Claude SubagentStart"))
    expect(hooks.hooks.SubagentStart).toHaveLength(1)
  } finally {
    warning.mockRestore()
  }
})

test("OpenCode omits only Whetstone's dependent recorder, retaining other hooks in its matcher", () => {
  const retained = { type: "command" as const, command: "echo retained-marker" }
  const hooks = { hooks: {
    PreToolUse: [{ matcher: "Task|Agent", hooks: [
      { type: "command" as const, command: 'bash "${CLAUDE_PLUGIN_ROOT}/hooks/inject-skills.sh"' },
      retained,
    ] }],
    SubagentStart: [{ hooks: [{ type: "command" as const, command: "echo start-marker" }] }],
  } }
  const warning = spyOn(console, "warn").mockImplementation(() => {})
  try {
    const bundle = convertClaudeToOpenCode(pluginWithHooks(hooks, "whetstone"), options)
    expect(bundle.plugins[0].content).toContain(JSON.stringify({ hooks: { PreToolUse: [{ matcher: "Task|Agent", hooks: [retained] }] } }))
    expect(bundle.plugins[0].content).not.toContain("inject-skills.sh")
    expect(warning).toHaveBeenCalledWith(expect.stringContaining("prompts will not be queued"))
  } finally {
    warning.mockRestore()
  }
})

test("OpenCode continues rejecting other unsupported events and supported-event hook types", () => {
  expect(() => convertClaudeToOpenCode(pluginWithHooks({ hooks: {
    SessionStart: [{ hooks: [{ type: "command", command: "true" }] }],
  } }), options)).toThrow("does not support Claude hook event SessionStart")
  expect(() => convertClaudeToOpenCode(pluginWithHooks({ hooks: {
    PreToolUse: [{ hooks: [{ type: "prompt", prompt: "Evaluate the call" }] }],
  } }), options)).toThrow("does not support prompt hooks")
})

test("OpenCode preserves another plugin's recorder-shaped command", () => {
  const recorder = { type: "command" as const, command: 'bash "${CLAUDE_PLUGIN_ROOT}/hooks/inject-skills.sh"' }
  const warning = spyOn(console, "warn").mockImplementation(() => {})
  try {
    const bundle = convertClaudeToOpenCode(pluginWithHooks({ hooks: {
      PreToolUse: [{ hooks: [recorder] }],
      SubagentStart: [{ hooks: [{ type: "command", command: "true" }] }],
    } }), options)
    expect(bundle.plugins[0].content).toContain(JSON.stringify(recorder))
    expect(warning).toHaveBeenCalledTimes(1)
  } finally {
    warning.mockRestore()
  }
})

test("Codex visibly skips SubagentStart without losing converted skills", () => {
  const plugin = pluginWithHooks({ hooks: { SubagentStart: [{ hooks: [{ type: "command", command: "true" }] }] } })
  plugin.agents.push({ name: "helper", description: "Help", body: "Read the task.", sourcePath: "/unused/helper.md" })
  const warning = spyOn(console, "warn").mockImplementation(() => {})
  try {
    const bundle = convertClaudeToCodex(plugin, options)
    expect(bundle.generatedSkills[0].name).toBe("helper")
    expect(warning).toHaveBeenCalledWith(expect.stringContaining("skipping Claude SubagentStart"))
  } finally {
    warning.mockRestore()
  }
})

test("OpenCode skips Whetstone queue-cleanup events with the recorder, but rejects them otherwise", () => {
  const cleanup = [{ matcher: "Task|Agent", hooks: [{ type: "command" as const, command: 'bash "${CLAUDE_PLUGIN_ROOT}/hooks/discard-subagent.sh"' }] }]
  const warning = spyOn(console, "warn").mockImplementation(() => {})
  try {
    const plugin = pluginWithHooks({ hooks: {
      PreToolUse: [{ matcher: "Task|Agent", hooks: [{ type: "command", command: 'bash "${CLAUDE_PLUGIN_ROOT}/hooks/inject-skills.sh"' }] }],
      PostToolUseFailure: cleanup,
      PermissionDenied: cleanup,
      SubagentStart: [{ hooks: [{ type: "command", command: "true" }] }],
    } }, "whetstone")
    expect(() => convertClaudeToOpenCode(plugin, options)).not.toThrow()
    expect(warning).toHaveBeenCalledWith(expect.stringContaining("PostToolUseFailure queue cleanup"))
    expect(warning).toHaveBeenCalledWith(expect.stringContaining("PermissionDenied queue cleanup"))
  } finally {
    warning.mockRestore()
  }
  expect(() => convertClaudeToOpenCode(pluginWithHooks({ hooks: { PostToolUseFailure: cleanup } }), options))
    .toThrow("does not support Claude hook event PostToolUseFailure")
})

test("OpenCode rejects malformed hook matchers and hooks with a config error", () => {
  for (const matcher of [null, { matcher: "*" }, { hooks: null }, { hooks: {} }]) {
    expect(() => convertClaudeToOpenCode(pluginWithHooks({ hooks: {
      PreToolUse: [matcher as never],
    } }), options)).toThrow("Invalid PreToolUse hook matcher: expected an object with a hooks array")
  }
  expect(() => convertClaudeToOpenCode(pluginWithHooks({ hooks: {
    PostToolUse: [{ hooks: [null as never] }],
  } }), options)).toThrow("Invalid PostToolUse hook: expected an object")
  // Whetstone's queue-cleanup check reads matchers before the matcher loop; a malformed one is not cleanup.
  const warning = spyOn(console, "warn").mockImplementation(() => {})
  try {
    for (const matcher of [null, { matcher: "*" }, { hooks: [null] }]) {
      expect(() => convertClaudeToOpenCode(pluginWithHooks({ hooks: {
        PreToolUse: [{ hooks: [{ type: "command", command: 'bash "${CLAUDE_PLUGIN_ROOT}/hooks/inject-skills.sh"' }] }],
        SubagentStart: [{ hooks: [{ type: "command", command: "true" }] }],
        PostToolUseFailure: [matcher as never],
      } }, "whetstone"), options)).toThrow("does not support Claude hook event PostToolUseFailure")
    }
  } finally {
    warning.mockRestore()
  }
})

// Each level the OpenCode converter checks gets one row per JSON type: rejected naming that level, or converted.
test("OpenCode hook levels reject every non-matching JSON type with a config error", () => {
  const command = { type: "command", command: "echo level-marker" }
  const noMatcher = "Invalid PreToolUse hook matcher: expected an object with a hooks array"
  const noHook = "Invalid PreToolUse hook: expected an object"
  const convert = (matcher: unknown) => convertClaudeToOpenCode(pluginWithHooks({ hooks: {
    PreToolUse: [matcher as never],
  } }), options)
  for (const [label, matcher, expected] of [
    // the matcher
    ["matcher object", { hooks: [command] }, "level-marker"],
    ["matcher array", [{ hooks: [command] }], noMatcher],
    ["matcher empty array", [], noMatcher],
    ["matcher string", "*", noMatcher],
    ["matcher number", 1, noMatcher],
    ["matcher boolean", true, noMatcher],
    ["matcher null", null, noMatcher],
    // the matcher's hooks list
    ["hooks object", { hooks: { 0: command } }, noMatcher],
    ["hooks array", { hooks: [command] }, "level-marker"],
    ["hooks empty array", { hooks: [] }, null],
    ["hooks string", { hooks: "echo" }, noMatcher],
    ["hooks number", { hooks: 1 }, noMatcher],
    ["hooks boolean", { hooks: true }, noMatcher],
    ["hooks null", { hooks: null }, noMatcher],
    // one hook
    ["hook object", { hooks: [command] }, "level-marker"],
    ["hook array", { hooks: [[command]] }, noHook],
    ["hook empty array", { hooks: [[]] }, noHook],
    ["hook string", { hooks: ["echo"] }, noHook],
    ["hook number", { hooks: [1] }, noHook],
    ["hook boolean", { hooks: [true] }, noHook],
    ["hook null", { hooks: [null] }, noHook],
  ] as const) {
    if (expected === noMatcher || expected === noHook) {
      expect(() => convert(matcher), label).toThrow(expected)
    } else if (expected === null) {
      expect(convert(matcher).plugins[0].content, label).toContain(JSON.stringify({ hooks: {} }))
    } else {
      expect(convert(matcher).plugins[0].content, label).toContain(expected)
    }
  }
})
