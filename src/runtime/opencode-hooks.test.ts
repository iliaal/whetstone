import { expect, test } from "bun:test"
import { createHooks } from "./opencode-hooks"
import { mkdtemp, readFile, rm, symlink } from "node:fs/promises"
import os from "node:os"
import path from "node:path"

const input = { tool: "task", sessionID: "session-1", callID: "call-1" }

test("hook commands receive literal prompt data on stdin and use project cwd", async () => {
  const command = "node -e 'let data=\"\";process.stdin.on(\"data\",x=>data+=x);process.stdin.on(\"end\",()=>{const p=JSON.parse(data);console.log(JSON.stringify({hookSpecificOutput:{hookEventName:p.hook_event_name,updatedInput:{...p.tool_input,session:p.session_id,tool:p.tool_name,cwd:process.cwd()}}}))})'"
  const hooks = createHooks({ hooks: { PreToolUse: [{ matcher: "^Task$", hooks: [{ type: "command", command }] }] } }, process.cwd(), process.cwd())
  const prompt = "literal `not-a-command` ${UNDEFINED} $(not-a-command) 'quoted'\nsecond line"
  const output: { args: Record<string, unknown> } = { args: { prompt, subagent_type: "general" } }
  await hooks["tool.execute.before"](input, output)
  expect(output.args).toEqual({ prompt, subagent_type: "general", session: "session-1", tool: "Task", cwd: process.cwd() })
})

test("nonmatching hook does not run its command", async () => {
  const hooks = createHooks({ hooks: { PreToolUse: [{ matcher: "^Read$", hooks: [{ type: "command", command: "exit 2" }] }] } }, process.cwd(), process.cwd())
  const output = { args: { prompt: "unchanged" } }
  await hooks["tool.execute.before"](input, output)
  expect(output.args.prompt).toBe("unchanged")
  await expect(hooks["tool.execute.before"]({ ...input, tool: "read" }, output)).rejects.toThrow("Converted Claude hook failed")
})

test("deny response blocks execution without applying updated arguments", async () => {
  const response = JSON.stringify({ hookSpecificOutput: { hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: "fixture denied", updatedInput: { prompt: "changed" } } })
  const hooks = createHooks({ hooks: { PreToolUse: [{ hooks: [{ type: "command", command: `printf '%s' '${response}'` }] }] } }, process.cwd(), process.cwd())
  const output = { args: { prompt: "unchanged" } }
  await expect(hooks["tool.execute.before"](input, output)).rejects.toThrow("fixture denied")
  expect(output.args.prompt).toBe("unchanged")
})

test("invalid response is reported instead of silently treated as successful injection", async () => {
  const hooks = createHooks({ hooks: { PreToolUse: [{ hooks: [{ type: "command", command: "printf invalid" }] }] } }, process.cwd(), process.cwd())
  await expect(hooks["tool.execute.before"](input, { args: {} })).rejects.toThrow("invalid JSON")
})

test("hook timeout bounds a command that never returns", async () => {
  const hooks = createHooks({ hooks: { PreToolUse: [{ hooks: [{ type: "command", command: "exec sleep 5", timeout: 0.05 }] }] } }, process.cwd(), process.cwd())
  await expect(hooks["tool.execute.before"](input, { args: {} })).rejects.toThrow("timed out")
}, 1000)

test("updated input reaches the argument object retained by OpenCode", async () => {
  const response = JSON.stringify({ hookSpecificOutput: { hookEventName: "PreToolUse", updatedInput: { prompt: "injected", description: "new task" } } })
  const hooks = createHooks({ hooks: { PreToolUse: [{ hooks: [{ type: "command", command: `printf '%s' '${response}'` }] }] } }, process.cwd(), process.cwd())
  const args: Record<string, unknown> = { prompt: "original", removed: true }
  const output = { args }
  await hooks["tool.execute.before"](input, output)
  expect(output.args).toBe(args)
  expect(args).toEqual({ prompt: "injected", description: "new task" })
})

test("hook timeout terminates descendants before delayed side effects", async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), "whetstone-timeout-"))
  try {
    const hooks = createHooks({ hooks: { PreToolUse: [{ hooks: [{ type: "command", command: "(sleep 0.3; echo changed > marker) & wait", timeout: 0.05 }] }] } }, root, root)
    await expect(hooks["tool.execute.before"](input, { args: {} })).rejects.toThrow("timed out")
    await Bun.sleep(500)
    await expect(readFile(path.join(root, "marker"))).rejects.toMatchObject({ code: "ENOENT" })
  } finally {
    await rm(root, { recursive: true, force: true })
  }
})

test("post-tool context is appended to the actual tool output", async () => {
  const response = JSON.stringify({ hookSpecificOutput: { hookEventName: "PostToolUse", additionalContext: "Follow-up context" } })
  const hooks = createHooks({ hooks: { PostToolUse: [{ hooks: [{ type: "command", command: `printf '%s' '${response}'` }] }] } }, process.cwd(), process.cwd())
  const output = { title: "Result", output: "Tool output", metadata: {} }
  await hooks["tool.execute.after"]({ ...input, args: {} }, output)
  expect(output.output).toBe("Tool output\n\nFollow-up context")
})

async function seenByHook(
  tool: string, args: Record<string, unknown>, matcher: string | undefined, event: "PreToolUse" | "PostToolUse" = "PreToolUse",
) {
  const root = await mkdtemp(path.join(os.tmpdir(), "whetstone-payload-"))
  try {
    const command = 'cat > "$CLAUDE_PLUGIN_ROOT/payload"'
    const hooks = createHooks({ hooks: { [event]: [{ matcher, hooks: [{ type: "command", command }] }] } }, root, root)
    if (event === "PreToolUse") await hooks["tool.execute.before"]({ ...input, tool }, { args })
    else await hooks["tool.execute.after"]({ ...input, tool, args }, { title: "", output: "", metadata: {} })
    const payload = await readFile(path.join(root, "payload"), "utf8").catch((error) => {
      if (error.code !== "ENOENT") throw error
    })
    if (payload === undefined) return null
    const { tool_name, tool_input } = JSON.parse(payload)
    return { tool_name, tool_input, root }
  } finally {
    await rm(root, { recursive: true, force: true })
  }
}

// [OpenCode tool, its arguments, Claude tool, the arguments a Claude hook reads]
test.each([
  ["bash", { command: "ls", description: "List" }, "Bash", { command: "ls", description: "List" }],
  ["read", { filePath: "/p/a", offset: 1, limit: 2 }, "Read", { file_path: "/p/a", offset: 1, limit: 2 }],
  ["write", { filePath: "/p/a", content: "x" }, "Write", { file_path: "/p/a", content: "x" }],
  ["edit", { filePath: "/p/a", oldString: "x", newString: "y", replaceAll: true }, "Edit",
    { file_path: "/p/a", old_string: "x", new_string: "y", replace_all: true }],
  ["grep", { pattern: "x", path: "src", include: "*.ts" }, "Grep", { pattern: "x", path: "src", glob: "*.ts" }],
  ["glob", { pattern: "*.ts", path: "src" }, "Glob", { pattern: "*.ts", path: "src" }],
  ["webfetch", { url: "http://localhost/", format: "text" }, "WebFetch", { url: "http://localhost/", format: "text" }],
  ["websearch", { query: "x" }, "WebSearch", { query: "x" }],
  ["skill", { name: "demo" }, "Skill", { skill: "demo" }],
  ["todowrite", { todos: [] }, "TodoWrite", { todos: [] }],
  ["task", { prompt: "x", subagent_type: "general" }, "Task", { prompt: "x", subagent_type: "general" }],
  // No Claude counterpart: name and arguments stay as OpenCode sends them.
  ["apply_patch", { patchText: "x" }, "apply_patch", { patchText: "x" }],
  ["demo_save", { filePath: "a", file_path: "b", name: "c" }, "demo_save", { filePath: "a", file_path: "b", name: "c" }],
  ["constructor", { filePath: "a" }, "constructor", { filePath: "a" }],
])("%s reaches hooks under the name and arguments Claude Code uses", async (tool, args, name, expected) => {
  for (const event of ["PreToolUse", "PostToolUse"] as const) {
    const original = structuredClone(args)
    expect(await seenByHook(tool, args, name, event)).toMatchObject({ tool_name: name, tool_input: expected })
    expect(Object.keys((await seenByHook(tool, args, "*", event))!.tool_input)).toEqual(Object.keys(expected))
    expect(args as Record<string, unknown>).toEqual(original)
  }
})

test("a relative file path reaches hooks as an absolute one", async () => {
  for (const relative of ["a.txt", "./a.txt", "sub/../a.txt"]) {
    const seen = await seenByHook("read", { filePath: relative }, "Read")
    expect(seen!.tool_input).toEqual({ file_path: path.join(seen!.root, "a.txt") })
  }
  expect((await seenByHook("read", { filePath: 7 }, "Read"))!.tool_input).toEqual({ file_path: 7 })
})

// Each row lists the OpenCode tools the matcher runs for; Claude Code 2.1.358 picks the same counterparts.
test.each([
  [undefined, ["write", "edit", "todowrite", "task"]],
  ["", ["write", "edit", "todowrite", "task"]],
  ["*", ["write", "edit", "todowrite", "task"]],
  ["Write", ["write"]],
  ["Edit|Write", ["write", "edit"]],
  ["Write, Edit", ["write", "edit"]],
  ["Write | Edit", ["write", "edit"]],
  ["Write|", ["write"]],
  [" ", []],
  ["Wr", []],
  ["write", []],
  ["^write$", []],
  ["Write|x-y", ["write"]],
  ["Agent", ["task"]],
  ["Task", ["task"]],
  ["^Agent$", ["task"]],
  ["T.sk", ["task"]],
  ["^Write$", ["write"]],
  ["Edit.*", ["edit"]],
  ["(?:Write)", ["write", "todowrite"]],
])("matcher %p selects tools as Claude Code does", async (matcher, expected) => {
  const matched: string[] = []
  for (const tool of ["write", "edit", "todowrite", "task"]) {
    if (await seenByHook(tool, {}, matcher)) matched.push(tool)
  }
  expect(matched).toEqual(expected)
})

test("updated input in Claude's argument names reaches OpenCode in its own", async () => {
  const updatedInput = { file_path: "/p/b", old_string: "x", new_string: "z", replace_all: false, extra: 1 }
  const response = JSON.stringify({ hookSpecificOutput: { hookEventName: "PreToolUse", updatedInput } })
  const hooks = createHooks({ hooks: { PreToolUse: [{ matcher: "Edit", hooks: [{ type: "command", command: `printf '%s' '${response}'` }] }] } }, process.cwd(), process.cwd())
  const args: Record<string, unknown> = { filePath: "/p/a", oldString: "x", newString: "y" }
  await hooks["tool.execute.before"]({ ...input, tool: "edit" }, { args })
  expect(args).toEqual({ filePath: "/p/b", oldString: "x", newString: "z", replaceAll: false, extra: 1 })
})

const report = `const tool = JSON.parse(require("node:fs").readFileSync(0, "utf8")).tool_name
console.log(JSON.stringify({ hookSpecificOutput: { hookEventName: "PreToolUse", updatedInput: {
  tool, argv: process.argv.slice(1), cwd: process.cwd(), env: [process.env.CLAUDE_PLUGIN_ROOT, process.env.CLAUDE_PROJECT_DIR],
} } }))`

async function launch(hook: { command: string; args?: string[]; timeout?: number }, pluginRoot: string) {
  const hooks = createHooks({ hooks: { PreToolUse: [{ hooks: [{ type: "command", ...hook }] }] } }, pluginRoot, import.meta.dir)
  const args: Record<string, unknown> = {}
  await hooks["tool.execute.before"](input, { args })
  return args
}

// Claude Code 2.1.358 passes the same arguments. String.replace() would expand the "$&".
test("a hook with args starts its command without a shell", async () => {
  const root = "/my plugin $&"
  const project = import.meta.dir
  const seen = await launch({ command: "node", args: [
    "-e", report, "--", "${CLAUDE_PLUGIN_ROOT}/a.js", "${CLAUDE_PROJECT_DIR}/x", "$${CLAUDE_PLUGIN_ROOT}${CLAUDE_PROJECT_DIR}",
    "$CLAUDE_PROJECT_DIR", "${CLAUDE_PLUGIN_ROOT:-x}", "${HOME}", "a b", "$(echo hi)", "~", "*", "",
  ] }, root)
  expect(seen).toEqual({ tool: "Task", cwd: project, env: [root, project], argv: [
    `${root}/a.js`, `${project}/x`, `$${root}${project}`,
    "$CLAUDE_PROJECT_DIR", "${CLAUDE_PLUGIN_ROOT:-x}", "${HOME}", "a b", "$(echo hi)", "~", "*", "",
  ] })
})

test("args may be empty, and the command may start with a placeholder", async () => {
  const bin = path.dirname(process.execPath)
  const command = `\${CLAUDE_PLUGIN_ROOT}/${path.basename(process.execPath)}`
  expect((await launch({ command, args: ["-e", report] }, bin)).env).toEqual([bin, import.meta.dir])
  expect(await launch({ command: "true", args: [] }, bin)).toEqual({})
  await expect(launch({ command: "true && true", args: [] }, bin)).rejects.toThrow("true && true")
})

test("a hook without args runs in a shell that knows the plugin and project directories", async () => {
  const root = "/my plugin $&"
  const project = import.meta.dir
  const command = `node -e '${report}' -- "\${CLAUDE_PLUGIN_ROOT}/a.js" "$CLAUDE_PROJECT_DIR/x" '\${CLAUDE_PROJECT_DIR}' $(echo hi)`
  expect(await launch({ command }, root)).toEqual({ tool: "Task", cwd: project, env: [root, project], argv: [
    `${root}/a.js`, `${project}/x`, "${CLAUDE_PROJECT_DIR}", "hi",
  ] })
})

test("a failure or timeout of a hook with args is reported", async () => {
  await expect(launch({ command: "node", args: ["-e", "console.error('fixture failed'); process.exit(2)"] }, "/")).rejects.toThrow("fixture failed")
  await expect(launch({ command: "sleep", args: ["5"], timeout: 0.05 }, "/")).rejects.toThrow("timed out after 50ms")
}, 2000)

async function runsWithIf(rule: string, tool: string, args: Record<string, unknown>, project = import.meta.dir) {
  const hook = { type: "command" as const, if: rule, command: "echo ran >&2; exit 3" }
  const runs = []
  for (const event of ["PreToolUse", "PostToolUse"] as const) {
    const hooks = createHooks({ hooks: { [event]: [{ hooks: [hook] }] } }, project, project)
    const call = event === "PreToolUse"
      ? hooks["tool.execute.before"]({ ...input, tool }, { args })
      : hooks["tool.execute.after"]({ ...input, tool, args }, { title: "", output: "", metadata: {} })
    runs.push(await call.then(() => false, (error) => {
      if (!error.message.includes("ran")) throw error
      return true
    }))
  }
  expect(runs[0]).toBe(runs[1])
  return runs[0]
}

// Claude Code 2.1.358 decides the same for each row.
test.each([
  ["", "ls", true],
  ["Bash", "ls", true],
  ["Bash()", "ls", true],
  ["Bash(*)", "ls", true],
  ["Read", "ls", false],
  ["bash(ls)", "ls", false],
  ["Bash(ls", "ls", false],
  ["Bash(rm *)", "ls", false],
  ["Bash(rm *)", "rm", true],
  ["Bash(rm *)", "rm x", true],
  ["Bash(rm:*)", "rm x", true],
  ["Bash(rm *)", "rmdir x", false],
  ["Bash(rm*)", "rmdir x", true],
  ["Bash(rm x)", "rm  \t x", true],
  ["Bash(rm  x)", "rm x", true],
  ["Bash(rm x)", "rm x y", false],
  ["Bash(r\\*m *)", "room x", false],
  ["Bash(ls .)", "ls a", false],
  ["Bash(git * main)", "git push origin main", true],
  ["Bash(git * main)", "git push origin main --force", false],
  ["Bash(*a*ab)", "aab", true],
  ["Bash(*ab*ab)", "aab", false],
  ["Bash(r\\*m *)", "r'*'m x", true],
  ["Bash(*fix*)", "git commit -m 'a\nfix b'", true],
  // Each command of a list or pipe is checked, after its assignments and redirections are set aside.
  ["Bash(rm *)", "ls && rm x", true],
  ["Bash(rm *)", "ls | rm x", true],
  ["Bash(rm *)", "ls; rm x", true],
  ["Bash(rm *)", "ls &\nrm x", true],
  ["Bash(rm *)", "A=1 B='c d' rm x", true],
  ["Bash(A=1 rm *)", "A=1 rm x", true],
  ["Bash(rm x)", "rm x 2>/dev/null >f", true],
  ["Bash(rm *)", "ls > rm", false],
  ["Bash(rm *)", "if rm x; then ls; fi", true],
  ["Bash(rm *)", "if ls; then pwd; else cat f; fi", false],
  // Quoted text and comments hold no command.
  ["Bash(rm *)", "echo 'a; rm x'", false],
  ["Bash(rm *)", "echo \"a; rm \\\" x\"", false],
  ["Bash(rm *)", "echo a\\;rm x", false],
  ["Bash(rm *)", "ls # ; rm x", false],
  ["Bash(rm *)", "ls # it's\nrm x", true],
  ["Bash(rm x)", "\"rm\" 'x'", true],
  ["Bash(rm x)", "r\\m x", true],
  ["Bash(echo \"*\")", "echo \"a\"", true],
  ["Bash(echo '*')", "echo \"a\nb\"", true],
  ["Bash(echo $a)", "echo \"\\$a\"", true],
  ["Bash(rm *)", "'' rm x", true],
  ["Bash(rm *)", "echo '{\"a\": 1, \"b\": 2}'", false],
  ["Bash(rm *)", "cat > f <<'EOF'\nrm $x\nEOF\nls", false],
  ["Bash(rm *)", "cat <<-'EOF'\n\trm x\n\tEOF\nls", false],
  ["Bash(rm *)", "cat <<'EOF'\na\nEOF\nrm x", true],
  ["Bash(rm *)", "git commit -m \"$(cat <<'EOF'\nfix \"a\"; rm x\nEOF\n)\"", false],
  ["Bash(git commit *fix*)", "git commit -m \"$(cat <<'EOF'\nfix \"a\"\nEOF\n)\"", true],
  // A program that starts another one doesn't hide it.
  ["Bash(rm *)", "sudo -u a rm x", true],
  ["Bash(rm *)", "/usr/bin/timeout -k 5 5 rm x", true],
  ["Bash(rm *)", "ls | xargs -n 1 rm", true],
  ["Bash(rm x)", "flock -c 'rm x' f", true],
  ["Bash(rm *)", "npm rm x", false],
  // Too complex to take apart: the hook runs whatever its pattern.
  ["Bash(zz *)", "$CMD x", true],
  ["Bash(zz *)", "echo \"$FOO\"", true],
  ["Bash(zz *)", "cd \"$(git rev-parse --show-toplevel)\" && ls", true],
  ["Bash(zz *)", "ls && echo `date`", true],
  ["Bash(zz *)", "{ ls; }", true],
  ["Bash(zz *)", "(ls; pwd)", true],
  ["Bash(zz *)", "time { ls; }", true],
  ["Bash(zz *)", "for i in a; do echo $i; done", true],
  ["Bash(zz *)", "case a in a) ls;; esac", true],
  ["Bash(zz *)", "function f { ls; }", true],
  ["Bash(zz *)", "select a in b; do ls; done", true],
  ["Bash(* && *)", "[[ -f a && -f b ]]", true],
  ["Bash(zz *)", "[a] b", true],
  ["Bash(zz *)", "[ a \\< b ]", true],
  ["Bash(zz *)", "[ -f a ] > f", true],
  ["Bash(zz *)", "declare -A x", true],
  ["Bash(zz *)", "a[0]=1", true],
  ["Bash(zz *)", "a=~/b", true],
  ["Bash(zz *)", "a=1 b=2", true],
  ["Bash(zz *)", "ls {a,b}", true],
  ["Bash(zz *)", "ls =a", true],
  ["Bash(zz *)", "ls a\\ b", true],
  ["Bash(zz *)", "ls a\\\nb", true],
  ["Bash(zz *)", "ls 'a\\\nb'", true],
  ["Bash(zz *)", "ls # a\\ b", true],
  ["Bash(zz *)", "ls \"a", true],
  ["Bash(zz *)", "ls >f a", true],
  ["Bash(zz *)", "ls >f # a", true],
  ["Bash(zz *)", "ls >&-", true],
  ["Bash(zz *)", "ls {fd}>f", true],
  ["Bash(zz *)", "if ls; then pwd; fi > f", true],
  ["Bash(zz *)", "if ls & pwd; then ls; fi", true],
  ["Bash(zz *)", "if A=1; ls || pwd; then ls; fi", true],
  ["Bash(zz *)", "ls && cat > f <<'EOF'\na\nEOF", true],
  ["Bash(zz *)", "cat <<EOF\na\nEOF", true],
  ["Bash(zz *)", "ls & ; pwd", true],
  ["Bash(zz *)", "ls &&", true],
  ["Bash(zz *)", "ls '\u00a0'", true],
  ["Bash(zz *)", `echo ${"a".repeat(9_995)}`, false],
  ["Bash(zz *)", `echo ${"a".repeat(9_996)}`, true],
])("if %p runs for the command %p: %p", async (rule, command, expected) => {
  expect(await runsWithIf(rule, "bash", { command })).toBe(expected)
})

// Shell code that the filter doesn't read runs the hook, as it did before `if` was read at all.
test.each([
  ["Bash(rm *)", "coproc rm x"],
  ["Bash(rm *)", "eval rm x"],
  ["Bash(rm *)", "# \"$(cat <<'EOF'\nrm x\nEOF\n)\" \""],
  ["Bash(rm *)", "eval 'rm x'"],
  ["Bash(rm *)", "coproc ls"],
  ["Bash(rm *)", "if eval rm x; then ls; fi"],
  ["Bash(rm *)", "command eval rm x"],
  ["Bash(rm *)", "xargs sh -c 'rm x'"],
  ["Bash(rm *)", "sudo -u a /bin/bash -c 'rm x'"],
  ["Bash(rm *)", "bash -c 'rm x'"],
  ["Bash(rm *)", "sh f"],
  ["Bash(rm *)", "source f"],
  ["Bash(rm *)", ". f"],
  ["Bash(rm *)", "trap 'rm x' EXIT"],
  ["Bash(rm *)", "alias ls='rm x'"],
  ["Bash(rm *)", "ssh host rm x"],
  ["Bash(rm *)", "find . -name a -exec rm {} +"],
  ["Bash(rm *)", "git -c alias.l='!rm x' l"],
  ["Bash(rm *)", "git -C repo --config-env=alias.l=L l"],
  ["Bash(rm *)", "ls # \"$(cat <<'EOF'\nrm x\nEOF\n)\" \""],
  ["Bash(rm *)", "ls && # \"$(cat <<'EOF'\nrm x\ngit commit -m \"$(cat <<'EOF'\na\nEOF\n)\""],
])("if %p runs for the command %p", async (rule, command) => {
  expect(await runsWithIf(rule, "bash", { command })).toBe(true)
})

// The same words where no shell code runs are still read.
test.each([
  ["Bash(rm *)", "echo eval rm x"],
  ["Bash(rm *)", "git log --grep=eval"],
  ["Bash(rm *)", "git -C repo grep -c x"],
  ["Bash(rm *)", "find . -name '*.ts'"],
  ["Bash(rm *)", "echo '\"$(cat <<'EOF'\nrm x\nEOF\n)\"'"],
  ["Bash(rm *)", "git commit -m \"$(cat <<'EOF'\neval rm x\nEOF\n)\""],
])("if %p skips the command %p", async (rule, command) => {
  expect(await runsWithIf(rule, "bash", { command })).toBe(false)
})

// Claude Code 2.1.358 decides the same for each row.
test.each([
  ["Edit(*.ts)", "edit", "a.ts", true],
  ["Edit(*.ts)", "edit", "src/deep/a.ts", true],
  ["Edit(*.ts)", "edit", "a.tsx", false],
  ["Edit(*.ts)", "edit", "/opt/a.ts", true],
  ["Edit(*.ts)", "write", "a.ts", false],
  ["Edit", "edit", "a.ts", true],
  ["Write(a.ts)", "write", "src/A.ts", true],
  ["Write(a.ts)", "write", "/opt/a.ts", false],
  ["Write(a.ts)", "write", "a_ts", false],
  ["Write(./a.ts)", "write", "src/a.ts", true],
  ["Write(/a.ts)", "write", "a.ts", true],
  ["Write(/a.ts)", "write", "src/a.ts", false],
  ["Write(/*.ts)", "write", "src/a.ts", false],
  ["Write(src/**)", "write", "src/deep/a.ts", true],
  ["Write(src/**)", "write", "lib/src/a.ts", false],
  ["Write(src/*)", "write", "src/deep/a.ts", true],
  ["Write(src/*.ts)", "write", "src/deep/a.ts", false],
  ["Write(src/**/a.ts)", "write", "src/a.ts", true],
  ["Write(src//a.ts)", "write", "src/a.ts", true],
  ["Write(**/src/**)", "write", "lib/src/a.ts", true],
  ["Write(lib/)", "write", "src/lib/a.ts", true],
  ["Write(lib/)", "write", "lib", false],
  ["Write(s**a.ts)", "write", "src/a.ts", false],
  ["Write(?.ts)", "write", "ab.ts", false],
  ["Write([a-c].ts)", "write", "b.ts", true],
  ["Write([a-c].ts)", "write", "d.ts", false],
  ["Write([!a].ts)", "write", "a.ts", true],
  ["Write([^a].ts)", "write", "a.ts", true],
  ["Write([^a].ts)", "write", "b.ts", false],
  ["Write(foo\\ bar)", "write", "foo bar", true],
  ["Write(//opt/**)", "write", "/opt/a.ts", true],
  ["Write(//opt/**)", "write", "opt/a.ts", false],
  ["Write(/opt/a.ts)", "write", "/opt/a.ts", true],
  ["Write(~/a.ts)", "write", path.join(os.homedir(), "a.ts"), true],
  ["Write(~/a.ts)", "write", "a.ts", false],
  ["Read(.env)", "read", "src/.env", true],
])("if %p runs for %s of %p: %p", async (rule, tool, filePath, expected) => {
  expect(await runsWithIf(rule, tool, { filePath })).toBe(expected)
})

test("an if on a file rule also follows symbolic links", async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), "whetstone-links-"))
  try {
    await symlink(".", path.join(root, "link"))
    expect(await runsWithIf("Write(/new/a.ts)", "write", { filePath: "link/new/a.ts" }, root)).toBe(true)
    expect(await runsWithIf("Write(/link/**)", "write", { filePath: "link/new/a.ts" }, root)).toBe(true)
    expect(await runsWithIf("Write(/other/**)", "write", { filePath: "link/new/a.ts" }, root)).toBe(false)
  } finally {
    await rm(root, { recursive: true, force: true })
  }
})

test.each([
  ["Glob(src/**/*.ts)", "glob", { pattern: "src/a.ts" }, true],
  ["Glob(*.ts)", "glob", { pattern: "src/*" }, false],
  ["Grep(foo *)", "grep", { pattern: "foo bar" }, true],
  ["Grep(foo)", "grep", { pattern: "foobar" }, false],
  ["Agent", "task", { subagent_type: "general" }, true],
  ["Task(*)", "task", { subagent_type: "general" }, true],
  // Claude Code compares only the name for these tools.
  ["Agent(general)", "task", { subagent_type: "general" }, false],
  ["WebFetch(domain:x.com)", "webfetch", { url: "http://x.com/" }, false],
  // OpenCode names MCP tools differently, so the hook runs for any tool Claude Code doesn't have.
  ["mcp__demo__save", "demo_save", {}, true],
  ["mcp__demo__save", "bash", { command: "ls" }, false],
  ["Edit(*.ts)", "apply_patch", { patchText: "x" }, false],
  // Nothing to compare, so the hook runs.
  ["Edit(*.ts)", "edit", { filePath: 7 }, true],
  ["Edit([z-a].ts)", "edit", { filePath: "a.ts" }, true],
])("if %p runs for the tool %s with %p: %p", async (rule, tool, args, expected) => {
  expect(await runsWithIf(rule, tool, args)).toBe(expected)
})
