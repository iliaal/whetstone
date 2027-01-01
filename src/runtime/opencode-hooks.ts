import { spawn } from "node:child_process"
import path from "node:path"

type CommandHook = { type: "command"; command: string; args?: string[]; timeout?: number }
type Matcher = { matcher?: string; hooks: CommandHook[] }
type HookConfig = { hooks: Record<string, Matcher[]> }
type ToolInput = { tool: string; sessionID: string; callID: string; args?: Record<string, unknown> }
type BeforeOutput = { args: Record<string, unknown> }
type AfterOutput = { title: string; output: string; metadata: Record<string, unknown> }

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
}

// OpenCode tool id -> Claude Code tool name, and the arguments the two spell differently.
// Any other tool (apply_patch, MCP and custom tools) keeps its OpenCode name and arguments.
const CLAUDE_TOOLS = new Map<string, { name: string; args?: [openCode: string, claude: string][] }>([
  ["bash", { name: "Bash" }],
  ["read", { name: "Read", args: [["filePath", "file_path"]] }],
  ["write", { name: "Write", args: [["filePath", "file_path"]] }],
  ["edit", { name: "Edit", args: [
    ["filePath", "file_path"], ["oldString", "old_string"], ["newString", "new_string"], ["replaceAll", "replace_all"],
  ] }],
  ["grep", { name: "Grep", args: [["include", "glob"]] }],
  ["glob", { name: "Glob" }],
  ["webfetch", { name: "WebFetch" }],
  ["websearch", { name: "WebSearch" }],
  ["skill", { name: "Skill", args: [["name", "skill"]] }],
  ["todowrite", { name: "TodoWrite" }],
  ["task", { name: "Task" }],
])

function renameKeys(args: Record<string, unknown>, names: [from: string, to: string][]): Record<string, unknown> {
  const renamed = new Map(names)
  return Object.fromEntries(Object.entries(args).map(([key, value]) => [renamed.get(key) ?? key, value]))
}

// Claude Code reads a matcher made only of these characters as a list of whole tool names,
// and anything else as an unanchored regular expression.
function matchesTool(matcher: string | undefined, toolName: string): boolean {
  if (!matcher || matcher === "*") return true
  // Claude Code renamed Task to Agent; a matcher may use either name.
  const names = toolName === "Task" ? ["Task", "Agent"] : [toolName]
  if (/^[A-Za-z0-9_\-, |]+$/.test(matcher)) {
    const listed = matcher.split(/[|,]/).map((name) => name.trim())
    return names.some((name) => listed.includes(name))
  }
  const pattern = new RegExp(matcher)
  return names.some((name) => pattern.test(name))
}

function execute(hook: CommandHook, payload: unknown, pluginRoot: string, cwd: string): Promise<string> {
  const timeout = (hook.timeout ?? 60) * 1000
  const variables = { CLAUDE_PLUGIN_ROOT: pluginRoot, CLAUDE_PROJECT_DIR: cwd }
  // With args, Claude Code starts the command without a shell, so it fills in these placeholders itself.
  const expand = (text: string) =>
    text.replace(/\$\{(CLAUDE_PLUGIN_ROOT|CLAUDE_PROJECT_DIR)\}/g, (_, name: keyof typeof variables) => variables[name])
  return new Promise((resolve, reject) => {
    const [file, args] = hook.args
      ? [expand(hook.command), hook.args.map(expand)]
      : ["bash", ["-c", hook.command]]
    const child = spawn(file, args, {
      cwd, env: { ...process.env, ...variables },
      detached: true, stdio: ["pipe", "pipe", "pipe"],
    })
    let stdout = ""
    let stderr = ""
    let bytes = 0
    function terminate(error: Error) {
      try {
        if (child.pid) process.kill(-child.pid, "SIGKILL")
      } catch (killError) {
        if ((killError as NodeJS.ErrnoException).code !== "ESRCH") {
          reject(killError)
          return
        }
      }
      reject(error)
    }
    const timer = setTimeout(() => terminate(new Error(`Converted Claude hook timed out after ${timeout}ms`)), timeout)
    child.on("error", (error) => {
      clearTimeout(timer)
      reject(error)
    })
    child.on("close", (code, signal) => {
      clearTimeout(timer)
      if (code !== 0) reject(new Error(`Converted Claude hook failed: ${stderr.trim() || signal || `exit ${code}`}`))
      else resolve(stdout)
    })
    child.stdout.setEncoding("utf8")
    child.stderr.setEncoding("utf8")
    for (const [stream, append] of [
      [child.stdout, (data: string) => { stdout += data }],
      [child.stderr, (data: string) => { stderr += data }],
    ] as const) {
      stream.on("data", (data: string) => {
        bytes += Buffer.byteLength(data)
        if (bytes > 1024 * 1024) terminate(new Error("Converted Claude hook exceeded output limit"))
        else append(data)
      })
    }
    // Hooks may exit successfully without consuming stdin; stdout still defines their result.
    child.stdin?.on("error", (error: NodeJS.ErrnoException) => {
      if (error.code !== "EPIPE") reject(error)
    })
    child.stdin?.end(JSON.stringify(payload))
  })
}

export function createHooks(config: HookConfig, pluginRoot: string, directory: string) {
  async function run(event: "PreToolUse" | "PostToolUse", input: ToolInput, output: BeforeOutput | AfterOutput) {
    const claudeTool = CLAUDE_TOOLS.get(input.tool)
    const toolName = claudeTool?.name ?? input.tool
    const argNames = claudeTool?.args ?? []
    for (const matcher of config.hooks[event] ?? []) {
      if (!matchesTool(matcher.matcher, toolName)) continue
      for (const hook of matcher.hooks) {
        const toolInput = renameKeys("args" in output ? output.args : input.args ?? {}, argNames)
        // OpenCode resolves a relative file path against the project directory; Claude Code hooks receive it absolute.
        if (claudeTool && typeof toolInput.file_path === "string") {
          toolInput.file_path = path.resolve(directory, toolInput.file_path)
        }
        const payload = {
          hook_event_name: event, session_id: input.sessionID, tool_use_id: input.callID,
          cwd: directory, tool_name: toolName, tool_input: toolInput,
          ...(event === "PostToolUse" ? { tool_response: output } : {}),
        }
        const stdout = await execute(hook, payload, pluginRoot, directory)
        if (!stdout.trim()) continue
        let response: unknown
        try { response = JSON.parse(stdout) } catch { throw new Error("Converted Claude hook returned invalid JSON") }
        if (!isRecord(response)) throw new Error("Converted Claude hook response must be an object")
        if (response.continue === false || response.decision === "block") {
          throw new Error(String(response.stopReason ?? response.reason ?? "Blocked by converted Claude hook"))
        }
        const specific = response.hookSpecificOutput
        if (specific === undefined) continue
        if (!isRecord(specific) || specific.hookEventName !== event) {
          throw new Error("Converted Claude hook returned a mismatched hook event")
        }
        if (specific.permissionDecision === "deny" || specific.permissionDecision === "ask") {
          throw new Error(String(specific.permissionDecisionReason ?? "Converted Claude hook requires approval"))
        }
        // An allow decision never overrides OpenCode's own permission policy.
        if (event === "PreToolUse" && "args" in output && specific.updatedInput !== undefined) {
          if (!isRecord(specific.updatedInput)) throw new Error("Converted Claude hook updatedInput must be an object")
          const updated = renameKeys(specific.updatedInput, argNames.map(([openCode, claude]) => [claude, openCode]))
          // OpenCode retains the original argument object when dispatching task tools.
          for (const key of Object.keys(output.args)) delete output.args[key]
          Object.defineProperties(output.args, Object.getOwnPropertyDescriptors(updated))
        }
        if (typeof specific.additionalContext === "string") {
          if ("output" in output) output.output += `\n\n${specific.additionalContext}`
          else if (input.tool === "task" && typeof output.args.prompt === "string") {
            output.args.prompt += `\n\n${specific.additionalContext}`
          } else throw new Error("Cannot attach converted hook context to this OpenCode tool")
        }
      }
    }
  }

  return {
    "tool.execute.before": (input: ToolInput, output: BeforeOutput) => run("PreToolUse", input, output),
    "tool.execute.after": (input: ToolInput, output: AfterOutput) => run("PostToolUse", input, output),
  }
}
