import type { ClaudeMcpServer } from "../types/claude"
import type { OpenCodeMcpServer } from "../types/opencode"
import { setOwn } from "./own-property"

// The references Claude Code expands; other text, such as `$VAR` or `${a.b}`, stays as written there.
const ENV_REFERENCE = /\$\{([A-Za-z_][A-Za-z0-9_]*)(:-[^}]*)?\}/g
// Claude Code sets these itself, so OpenCode has no value for them.
const CLAUDE_CODE_VARS = new Set(["CLAUDE_PLUGIN_ROOT", "CLAUDE_PLUGIN_DATA", "CLAUDE_PROJECT_DIR"])
// Claude Code reads these credentials as empty in a remote server's url and headers; OpenCode would send
// them. Built from about 5,900 names tried with Claude Code 2.1.358, with some prefixes widened.
const WITHHELD_FROM_REMOTE = new RegExp(
  "^(?:" + [
    "(?:ACTIONS|ANTHROPIC|CCR|CLAUDE|INPUT|OTEL|SELF_HOSTED_RUNNER)_.*",
    "(?:ALL|HTTPS?)_PROXY",
    "AWS_(?:BEARER|CONTAINER|SECRET|SESSION|WEB_IDENTITY)_.*",
    "AZURE_(?:CLIENT_CERTIFICATE|CLIENT_SECRET|FEDERATED|PASSWORD).*",
    "(?:CARGO_REGISTRY|DEFAULT_WORKFLOW|NODE_AUTH|NPM|OVERRIDE_GITHUB|PYPI|UV_PUBLISH)_TOKEN",
    "ALL_INPUTS|CLOUDSDK_AUTH_ACCESS_TOKEN|CONAN_PASSWORD|GEM_HOST_API_KEY|GIT_CONFIG_PARAMETERS",
    "GOOGLE_APPLICATION_CREDENTIALS|IDENTITY_HEADER|MCP_CLIENT_SECRET|MCP_XAA_IDP_CLIENT_SECRET|MSI_SECRET",
    "PIP_INDEX_URL|POETRY_PYPI_TOKEN_.*|SSH_SIGNING_KEY|TWINE_PASSWORD",
  ].join("|") + ")$",
  "i",
)

/** Convert Claude Code MCP servers, writing `${VAR}` references as OpenCode's `{env:VAR}`. */
export function convertMcpForOpenCode(servers: Record<string, ClaudeMcpServer>): Record<string, OpenCodeMcpServer> {
  const result: Record<string, OpenCodeMcpServer> = {}
  for (const [name, server] of Object.entries(servers)) {
    const remote = !server?.command
    const copied = new Set<string>()
    const translate = <T>(value: T, field: string): T => {
      if (typeof value !== "string") return value
      return value.replace(ENV_REFERENCE, (text, variable: string, fallback?: string) => {
        if (
          fallback !== undefined || CLAUDE_CODE_VARS.has(variable) || breaksConfigText(variable) ||
          (remote && WITHHELD_FROM_REMOTE.test(variable))
        ) {
          copied.add(field)
          return text
        }
        return `{env:${variable}}`
      }) as T
    }

    if (server?.command) {
      setOwn(result, name, {
        type: "local",
        command: [translate(server.command, "command"), ...(server.args ?? []).map((arg) => translate(arg, "args"))],
        environment: mapRecord(server.env, (value, key) =>
          // OpenCode passes its own environment to local servers, so this works for a value of any shape.
          value === `\${${key}}` && /^[A-Za-z_]\w*$/.test(key) && !CLAUDE_CODE_VARS.has(key) ? undefined : translate(value, `env.${key}`)),
        enabled: true,
      })
    } else if (server?.url) {
      setOwn(result, name, {
        type: "remote",
        url: translate(server.url, "url"),
        headers: mapRecord(server.headers, (value, key) => translate(value, `headers.${key}`)),
        enabled: true,
      })
    }

    if (copied.size > 0) {
      console.warn(`MCP server ${name}: \${...} in ${[...copied].join(", ")} was copied as text, because OpenCode has no safe equivalent`)
    }
  }
  return result
}

// OpenCode substitutes {env:VAR} in the config text before parsing it, so a value with a quote, a
// backslash or a line break (JSON, a Windows path) would keep OpenCode from loading the whole file.
function breaksConfigText(variable: string): boolean {
  const value = process.env[variable] ?? ""
  return JSON.stringify(value) !== `"${value}"`
}

// Leaves out entries that map to undefined.
function mapRecord(
  record: Record<string, string> | undefined,
  map: (value: string, key: string) => string | undefined,
): Record<string, string> | undefined {
  if (typeof record !== "object" || record === null || Array.isArray(record)) return record
  const result: Record<string, string> = {}
  for (const [key, value] of Object.entries(record)) {
    const mapped = map(value, key)
    if (mapped !== undefined) setOwn(result, key, mapped)
  }
  return result
}
