import type { ClaudeMcpServer } from "../types/claude"
import type { OpenCodeMcpServer } from "../types/opencode"
import { canReferenceVariable, ENV_REFERENCE } from "./claude-env"
import { setOwn } from "./own-property"

/** Convert Claude Code MCP servers, writing `${VAR}` references as OpenCode's `{env:VAR}`. */
export function convertMcpForOpenCode(servers: Record<string, ClaudeMcpServer>): Record<string, OpenCodeMcpServer> {
  const result: Record<string, OpenCodeMcpServer> = {}
  for (const [name, server] of Object.entries(servers)) {
    const remote = !server?.command
    const copied = new Set<string>()
    const translate = <T>(value: T, field: string): T => {
      if (typeof value !== "string") return value
      return value.replace(ENV_REFERENCE, (text, variable: string, fallback?: string) => {
        if (fallback !== undefined || !canReferenceVariable(variable, remote) || breaksConfigText(variable)) {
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
          value === `\${${key}}` && /^[A-Za-z_]\w*$/.test(key) && canReferenceVariable(key, remote) ? undefined : translate(value, `env.${key}`)),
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
