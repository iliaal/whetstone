import { mkdtemp, readFile, rm } from "fs/promises"
import os from "os"
import path from "path"
import { afterEach, beforeEach, expect, spyOn, test } from "bun:test"
import { convertClaudeToOpenCode } from "../converters/claude-to-opencode"
import { syncToOpenCode } from "../sync/opencode"
import type { ClaudeMcpServer } from "../types/claude"
import { convertMcpForOpenCode } from "./opencode-mcp"

const saved = new Map<string, string | undefined>()
function setEnv(name: string, value?: string): void {
  if (!saved.has(name)) saved.set(name, process.env[name])
  if (value === undefined) delete process.env[name]
  else process.env[name] = value
}

let warn: ReturnType<typeof spyOn>
beforeEach(() => {
  for (const name of ["SERVICE_ID", "OTHER", "NPM_TOKEN", "_a1"]) setEnv(name)
  warn = spyOn(console, "warn").mockImplementation(() => {})
})
afterEach(() => {
  warn.mockRestore()
  for (const [name, value] of [...saved]) setEnv(name, value)
  saved.clear()
})

const url = "https://example.com/mcp"
const local = (command: unknown[], environment?: unknown) => ({ type: "local", command, environment, enabled: true })
const remote = (address: string, headers?: unknown) => ({ type: "remote", url: address, headers, enabled: true })

// Server, its OpenCode form, and the fields named in the warning about references copied as text.
const cases: [string, unknown, unknown, string | null][] = [
  ["env under its own name", { command: "node", env: { SERVICE_ID: "${SERVICE_ID}", MODE: "test" } },
    local(["node"], { MODE: "test" }), null],
  ["env under another name", { command: "node", env: { SERVICE_ID: "${OTHER}" } },
    local(["node"], { SERVICE_ID: "{env:OTHER}" }), null],
  ["env inside other text", { command: "node", env: { SERVICE_ID: "id ${SERVICE_ID}/${OTHER}" } },
    local(["node"], { SERVICE_ID: "id {env:SERVICE_ID}/{env:OTHER}" }), null],
  ["command and args", { command: "${OTHER}/node", args: ["--id=${SERVICE_ID}", "${_a1}"] },
    local(["{env:OTHER}/node", "--id={env:SERVICE_ID}", "{env:_a1}"]), null],
  ["url and headers", { url: "https://${OTHER}/mcp", headers: { Authorization: "Bearer ${SERVICE_ID}", "X-Mode": "test" } },
    remote("https://{env:OTHER}/mcp", { Authorization: "Bearer {env:SERVICE_ID}", "X-Mode": "test" }), null],
  ["defaults", { command: "node", args: ["${OTHER:-a}", "${OTHER:-${SERVICE_ID}}"], env: { SERVICE_ID: "${SERVICE_ID:-}" } },
    local(["node", "${OTHER:-a}", "${OTHER:-${SERVICE_ID}}"], { SERVICE_ID: "${SERVICE_ID:-}" }), "args, env.SERVICE_ID"],
  ["variables only Claude Code sets", {
    command: "${CLAUDE_PLUGIN_ROOT}/run", args: ["${CLAUDE_PROJECT_DIR}", "${OTHER}"],
    env: { CLAUDE_PLUGIN_DATA: "${CLAUDE_PLUGIN_DATA}" },
  }, local(["${CLAUDE_PLUGIN_ROOT}/run", "${CLAUDE_PROJECT_DIR}", "{env:OTHER}"], { CLAUDE_PLUGIN_DATA: "${CLAUDE_PLUGIN_DATA}" }),
    "command, args, env.CLAUDE_PLUGIN_DATA"],
  ["text Claude Code leaves alone", { command: "node", args: ["$OTHER", "${}", "${a.b}", "${9x}", "${OTHER"], env: { "a.b": "${a.b}", "9x": "${9x}" } },
    local(["node", "$OTHER", "${}", "${a.b}", "${9x}", "${OTHER"], { "a.b": "${a.b}", "9x": "${9x}" }), null],
  ["a credential for a local server", { command: "node", env: { SERVICE_ID: "${NPM_TOKEN}" } },
    local(["node"], { SERVICE_ID: "{env:NPM_TOKEN}" }), null],
  ["values that are not strings", { command: "node", args: [3], env: { SERVICE_ID: 4 } }, local(["node", 3], { SERVICE_ID: 4 }), null],
  ["null env", { command: "node", env: null }, local(["node"], null), null],
  ["array headers", { url, headers: ["${OTHER}"] }, remote(url, ["${OTHER}"]), null],
]

for (const [label, server, expected, copied] of cases) {
  test(`OpenCode conversion of environment references: ${label}`, () => {
    expect(convertMcpForOpenCode({ demo: server as ClaudeMcpServer })).toStrictEqual({ demo: expected } as never)
    expect(warn.mock.calls).toEqual(copied === null ? [] : [
      [`MCP server demo: \${...} in ${copied} was copied as text, because OpenCode has no safe equivalent`],
    ])
  })
}

test.each(['{"a":1}', "C:\\dir", "a\nb"])("a value that would break OpenCode's config text is not referenced: %j", (value) => {
  setEnv("SERVICE_ID", value)
  const server = { command: "node", args: ["${SERVICE_ID}"], env: { SERVICE_ID: "${SERVICE_ID}" } }
  expect(convertMcpForOpenCode({ demo: server })).toEqual({ demo: local(["node", "${SERVICE_ID}"], {}) } as never)
  expect(warn).toHaveBeenCalledTimes(1)
})

test("an ordinary value set now is still referenced", () => {
  setEnv("SERVICE_ID", "caf\u00e9 'x' /a")
  expect(convertMcpForOpenCode({ demo: { url, headers: { "X-Id": "${SERVICE_ID}" } } }).demo.headers).toEqual({ "X-Id": "{env:SERVICE_ID}" })
})

test("an env entry named __proto__ is kept", () => {
  const server = JSON.parse('{"command": "node", "env": {"__proto__": "${OTHER}"}}') as ClaudeMcpServer
  const environment = convertMcpForOpenCode({ demo: server }).demo.environment ?? {}
  expect(Object.getOwnPropertyDescriptor(environment, "__proto__")?.value).toBe("{env:OTHER}")
})

const withheld = [
  "ACTIONS_RUNTIME_TOKEN", "ANTHROPIC_API_KEY", "anthropic_api_key", "CCR_AGENT_PROXY_TOKEN_FILE_DESCRIPTOR",
  "CLAUDE_CODE_OAUTH_TOKEN", "INPUT_ANTHROPIC_API_KEY", "OTEL_EXPORTER_OTLP_ENDPOINT", "SELF_HOSTED_RUNNER_POOL_SECRET",
  "ALL_PROXY", "HTTP_PROXY", "https_proxy", "AWS_BEARER_TOKEN_BEDROCK", "AWS_CONTAINER_AUTHORIZATION_TOKEN",
  "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN", "AWS_WEB_IDENTITY_TOKEN_FILE", "AZURE_CLIENT_CERTIFICATE_PASSWORD",
  "AZURE_CLIENT_SECRET", "AZURE_FEDERATED_TOKEN_FILE", "AZURE_PASSWORD", "CARGO_REGISTRY_TOKEN", "DEFAULT_WORKFLOW_TOKEN",
  "NODE_AUTH_TOKEN", "NPM_TOKEN", "OVERRIDE_GITHUB_TOKEN", "PYPI_TOKEN", "UV_PUBLISH_TOKEN", "ALL_INPUTS",
  "CLOUDSDK_AUTH_ACCESS_TOKEN", "CONAN_PASSWORD", "GEM_HOST_API_KEY", "GIT_CONFIG_PARAMETERS", "GOOGLE_APPLICATION_CREDENTIALS",
  "IDENTITY_HEADER", "MCP_CLIENT_SECRET", "MCP_XAA_IDP_CLIENT_SECRET", "MSI_SECRET", "PIP_INDEX_URL",
  "POETRY_PYPI_TOKEN_PYPI", "SSH_SIGNING_KEY", "TWINE_PASSWORD",
]
test("credentials Claude Code withholds from remote servers are not referenced there", () => {
  for (const name of withheld) setEnv(name)
  const headers = Object.fromEntries(withheld.map((name) => [name, `v \${${name}}`]))
  const address = `${url}/\${NPM_TOKEN}`
  expect(convertMcpForOpenCode({ demo: { url: address, headers } })).toEqual({ demo: remote(address, headers) } as never)
  expect(warn.mock.calls[0][0]).toContain(`url, ${withheld.map((name) => `headers.${name}`).join(", ")} was`)
})

test("names that only resemble a withheld credential are referenced for remote servers", () => {
  const names = ["API_KEY", "GITHUB_TOKEN", "MY_NPM_TOKEN", "NPM_TOKEN_2", "AWS_REGION", "AWS_ACCESS_KEY_ID", "AZURE_CLIENT_ID", "NO_PROXY", "MY_ANTHROPIC_KEY"]
  for (const name of names) setEnv(name)
  const headers = convertMcpForOpenCode({ demo: { url, headers: Object.fromEntries(names.map((name) => [name, `\${${name}}`])) } }).demo.headers
  expect(headers).toEqual(Object.fromEntries(names.map((name) => [name, `{env:${name}}`])))
  expect(warn).not.toHaveBeenCalled()
})

test("OpenCode sync and conversion both translate references", async () => {
  const mcpServers = { demo: { url, headers: { "X-Id": "${SERVICE_ID}" } } }
  const expected = { demo: remote(url, { "X-Id": "{env:SERVICE_ID}" }) }
  const bundle = convertClaudeToOpenCode(
    { root: ".", manifest: { name: "demo", version: "1.0.0" }, agents: [], commands: [], skills: [], mcpServers },
    { agentMode: "subagent", inferTemperature: false, permissions: "none" },
  )
  expect(bundle.config.mcp).toEqual(expected as never)

  const root = await mkdtemp(path.join(os.tmpdir(), "whetstone-opencode-mcp-"))
  try {
    await syncToOpenCode({ skills: [], mcpServers }, root)
    expect(JSON.parse(await readFile(path.join(root, "opencode.json"), "utf8")).mcp).toEqual(expected)
  } finally {
    await rm(root, { recursive: true, force: true })
  }
})
