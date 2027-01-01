import { spawn } from "node:child_process"
import { realpathSync } from "node:fs"
import os from "node:os"
import path from "node:path"

type CommandHook = { type: "command"; command: string; args?: string[]; timeout?: number; if?: string }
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

// A `*` matches any text, and a last ` *` also matches nothing.
function matchesText(pattern: string, text: string): boolean {
  const parts = [""]
  for (const piece of pattern.replace(/:\*$/, " *").match(/\\[*\\]|\*\*\/|[^]/g) ?? []) {
    if (piece === "*" || piece === "**/") parts.push("")
    else parts[parts.length - 1] += piece.slice(-1)
  }
  const [first, ...middle] = parts
  const last = middle.pop()
  if (last === undefined) return text === first
  if (pattern.endsWith("*") && middle.length === 0 && first === `${text} `) return true
  if (!text.startsWith(first)) return false
  let end = first.length
  for (const part of middle) {
    const found = text.indexOf(part, end)
    if (found < 0) return false
    end = found + part.length
  }
  return text.endsWith(last) && text.length >= end + last.length
}

// A file rule reads like a .gitignore line: `//` starts at the file system root, `~/` at home and `/` at
// the project. One that starts with `*` is also compared with the whole absolute path.
function matchesPath(pattern: string, file: string, directory: string): boolean {
  if (pattern === file || (pattern.startsWith("*") && matchesText(pattern, file))) return true
  const base = pattern.startsWith("//") ? path.parse(directory).root : pattern.startsWith("~/") ? os.homedir() : directory
  const rule = pattern.replace(/^(\/(?=\/)|~(?=\/)|\.\/)/, "").replace(/\/{2,}/g, "/")
  const relative = path.relative(base, file).split(path.sep).join("/")
  if (/^\.\.(\/|$)/.test(relative)) return false
  const anchored = rule.slice(0, -1).includes("/")
  const source = rule.replace(/^\//, "").replace(/\/$/, "")
    .replace(/\\.|\[[^\]]+\]|(?<=^|\/)\*\*\/|\/\*\*$|\*+|[.+?^${}()|[\]\\]/g, (part) =>
      part === "**/" ? "(?:.*/)?" : part === "/**" ? "(?:/.*)?" : part === "?" ? "[^/]"
        : part[0] === "*" ? "[^/]*"
        : part.length > 2 ? part.replace(/(?<!^)[[\\^]/g, "\\$&")
        : part.length === 2 ? `\\${part[1]}` : `\\${part}`)
  // A rule that names a folder covers everything below it.
  const tail = rule.endsWith("/") ? "/" : "(?:/|$)"
  try {
    return new RegExp(`^${anchored ? "" : "(?:.*/)?"}${source}${tail}`, "is").test(relative)
  } catch {
    return true // a character range written backwards, as in [z-a]
  }
}

// Follows symbolic links, also above a file that doesn't exist yet.
function realPath(file: string): string {
  try {
    return realpathSync(file)
  } catch {
    const parent = path.dirname(file)
    return parent === file ? file : path.join(realPath(parent), path.basename(file))
  }
}

// Programs whose arguments hold the command that runs, as in `sudo rm x` or `timeout 5 rm x`.
const WRAPPERS = new Set(("builtin busybox chrt command doas env exec flock ionice ltrace nice nocorrect noglob nohup"
  + " nsenter parallel pkexec script setsid stdbuf strace sudo taskset time timeout unshare watch xargs").split(" "))
// Commands that run shell code or a file the filter can't see, as in `eval rm x` or `bash -c 'rm x'`.
const EVALUATORS = new Set((". alias ash bash bind complete compgen coproc csh dash enable eval fc fish hash ksh mapfile"
  + " mksh readarray sh source ssh su tcsh trap zsh").split(" "))
const KEYWORDS = new Set(["!", "if", "then", "elif", "else", "while", "until", "do"])
const DECLARATIONS = new Set(["declare", "export", "local", "readonly", "typeset", "unset"])
// "$(cat <<'EOF' ... EOF)", the usual way to pass a commit message, is plain text. It is read as part of a
// word, so the same text in a comment or between single quotes is not.
const QUOTED_MESSAGE = /"\$\(cat <<'(\w+)'\n([^]*?\n)?\1\n?[ \t]*\)"/g
const MESSAGE_PART = /"\$\(cat <<'(?<message>\w+)'\n(?:[^]*?\n)??\k<message>\n?[ \t]*\)"/.source
const SHELL_PIECE = new RegExp([
  /(?<blank>[ \t]+|(?<=^|[ \t\n])\\\n)|(?<comment>(?<=^|[ \t\n;&|])#[^\n]*)/,
  /(?<heredoc><<-?)[ \t]*(?<quote>['"])(?<end>[^'"\n]+)\k<quote>[ \t]*\n(?:[^]*?\n)??\t*\k<end>(?=\n|$)/,
  /(?<redirect>(?:&>>?|(?:(?<=^|[ \t\n;&|])\d+)?(?:>>|>\||[<>]&|[<>]))[ \t]*(?!-|!))/,
  /(?<operator>&&|\|[|&]?|[;&\n])/,
  new RegExp(`(?<word>(?:[^\\s'"\\\\$\`;&|<>()]|'[^']*'|${MESSAGE_PART}|"(?:[^"\\\\$\`]|\\\\[^\\n])*"|\\\\[^\\s])+)`),
].map((part) => part.source).join("|"), "y")

// Whether git's own options, before its subcommand, set a configuration value.
function gitConfigOverride(args: string[]): boolean {
  for (let i = 0; i < args.length && args[i].startsWith("-"); i++) {
    if (/^(-c|--config-env)/.test(args[i])) return true
    if (["-C", "--git-dir", "--work-tree", "--namespace", "--exec-path"].includes(args[i])) i++
  }
  return false
}

// The simple commands in a script, each as the texts a Bash rule is compared with. Undefined when the
// script uses anything not read here (variables, substitutions, subshells, functions, ...).
function readCommands(source: string): string[][] | undefined {
  if (source.length > 10_000) return undefined
  const asText = (raw: string) => raw.replace(QUOTED_MESSAGE, (_, _end, text = "") => `"${text.replace(/["\\$`]/g, "\\$&")}"`)
  if (/[^\P{C}\n\t]|[^\P{Z} ]|[^ \t\n]\\\n|\\[ \t]/u.test(asText(source))) return undefined
  const commands: string[][] = []
  let words: { raw: string; text: string }[] = []
  let start = 0
  let redirected: "target" | "done" | undefined
  let open = false
  // Claude Code often can't split a script that has an `if` or a loop as well as a job or a bare assignment.
  let compound = false
  let hindered = false

  function finish(operator: string): boolean {
    if (redirected === "target") return false
    if (words.length === 0 && redirected === undefined) {
      if (operator !== "\n" && operator !== "") return false
      if (operator === "" && open) return false
    } else open = operator.length === 2 || operator === "|"
    const command = words.slice(start)
    if (command.length === 0 && words.length > (redirected === undefined ? 1 : 0)) return false
    hindered ||= command.length === 0 && words.length > 0
    const name = command[0]?.text ?? ""
    if (DECLARATIONS.has(name) && command.slice(1).some(({ raw }) => !/^[A-Za-z_]\w*(=|$)/.test(raw))) return false
    if (command.length > 0) {
      const program = (word: { text: string }) => word.text.slice(word.text.lastIndexOf("/") + 1)
      const wraps = WRAPPERS.has(program(command[0]))
      // A wrapper's arguments may name the program it starts, so each of them is checked.
      if ((wraps ? command : command.slice(0, 1)).some((word) => EVALUATORS.has(program(word)))) return false
      // find -exec starts a command, and git -c can set an alias or pager that runs shell code.
      if (program(command[0]) === "find" && command.some(({ text }) => /^-(exec|ok)(dir)?$/.test(text))) return false
      if (program(command[0]) === "git" && gitConfigOverride(command.slice(1).map(({ text }) => text))) return false
      const texts: string[] = []
      for (let i = 0; i < (wraps ? words.length : start + 1); i++) {
        const rest = words.slice(i)
        texts.push(rest.map(({ raw }) => raw).join(" "), rest.map(({ text }) => text).join(" ").trim(),
          rest.map(({ raw, text }) => raw === text ? raw : `'${text}'`).join(" "))
        if (wraps) texts.push(words[i].text)
      }
      commands.push(texts)
    }
    words = []
    start = 0
    redirected = undefined
    return true
  }

  for (SHELL_PIECE.lastIndex = 0; SHELL_PIECE.lastIndex < source.length;) {
    const piece = SHELL_PIECE.exec(source)?.groups
    if (!piece || (piece.comment !== undefined && redirected !== undefined)) return undefined
    if (piece.heredoc !== undefined && redirected !== undefined && commands.length > 0) return undefined
    if (piece.operator !== undefined) {
      hindered ||= piece.operator === "&"
      if (!finish(piece.operator)) return undefined
    } else if (piece.redirect !== undefined) {
      if (redirected === "target" || ["fi", "done", "["].includes(words[start]?.raw)) return undefined
      redirected = "target"
    } else if (piece.word !== undefined) {
      const raw = asText(piece.word)
      const bare = raw.replace(/'[^']*'|"(?:[^"\\]|\\.)*"/g, "")
      if (bare.startsWith("=") || (bare.includes("{") && /,|\.\./.test(bare))) return undefined
      if (raw === "{" || (raw.endsWith("}") && /[<>]/.test(source[SHELL_PIECE.lastIndex] ?? ""))) return undefined
      if (redirected === "target") {
        redirected = "done"
        continue
      }
      if (redirected === "done") return undefined
      if (words.length === start) {
        if (raw === "select" || /^\[./.test(raw)) return undefined
        if (words.length === 0 && KEYWORDS.has(raw)) {
          compound ||= raw !== "!"
          continue
        }
        const assignment = /^[A-Za-z_]\w*(\[|\+?=)/.exec(raw)
        if (assignment) {
          if (assignment[1] === "[" || raw.includes("~")) return undefined
          start++
        }
      }
      if (words[start]?.raw === "[" && raw.startsWith("\\")) return undefined
      const text = raw.replace(/'([^']*)'|"((?:[^"\\]|\\.)*)"|\\(.)/gs, (_, single, double, escaped) =>
        single ?? double?.replace(/\\(["\\$`])/g, "$1") ?? escaped)
      words.push({ raw, text })
    }
  }
  return finish("") && !(compound && hindered) ? commands : undefined
}

// The argument that the pattern in an `if` rule is compared with.
const RULE_FIELDS = new Map([
  ["Bash", "command"], ["Read", "file_path"], ["Edit", "file_path"], ["Write", "file_path"], ["Grep", "pattern"], ["Glob", "pattern"],
])

// Claude Code runs a hook with an `if` only when this permission rule fits the call. The hook also runs
// when a Bash command is too complex to read, as it does there.
function matchesRule(rule: unknown, toolName: string, input: Record<string, unknown>, directory: string): boolean {
  if (typeof rule !== "string" || rule === "") return true
  const [, name, argument] = /^([^()]+)(?:\(([^]*)\))?$/.exec(rule) ?? []
  // OpenCode names MCP tools differently, so the rule can't be compared with them.
  if (name?.startsWith("mcp__")) return !/^[A-Z]/.test(toolName)
  if (name !== toolName && !(name === "Agent" && toolName === "Task")) return false
  const pattern = argument?.trim()
  if (!pattern || pattern === "*") return true
  const field = RULE_FIELDS.get(toolName)
  // Claude Code compares no other tool's arguments with an `if` rule.
  if (field === undefined) return false
  const value = input[field]
  if (typeof value !== "string") return true
  if (field === "pattern") return matchesText(pattern, value)
  if (field === "file_path") {
    return matchesPath(pattern, value, directory) || matchesPath(pattern, realPath(value), realPath(directory))
  }
  const collapsed = pattern.replace(/[ \t]+/g, " ")
  return readCommands(value)?.some((texts) => texts.some((text) => matchesText(collapsed, text))) ?? true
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
        if (!matchesRule(hook.if, toolName, toolInput, directory)) continue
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
