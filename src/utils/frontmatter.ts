import { dump, load } from "js-yaml"

export type FrontmatterResult = {
  data: Record<string, unknown>
  body: string
}

export function parseFrontmatter(raw: string): FrontmatterResult {
  const firstEnd = raw.indexOf("\n")
  // Like the closing delimiter, the opener must start in column zero; only a UTF-8 BOM may precede it.
  if (firstEnd === -1 || raw.slice(0, firstEnd).replace(/^\uFEFF/, "").trimEnd() !== "---") {
    return { data: {}, body: raw }
  }

  let lineStart = firstEnd + 1
  let lineEnd = raw.indexOf("\n", lineStart)
  while (raw.slice(lineStart, lineEnd === -1 ? raw.length : lineEnd).trimEnd() !== "---") {
    if (lineEnd === -1) return { data: {}, body: raw }
    lineStart = lineEnd + 1
    lineEnd = raw.indexOf("\n", lineStart)
  }

  // The original split/join normalizes CRLF but preserves standalone CR and
  // excludes the newline immediately before the closing delimiter.
  const yamlEnd = lineStart === firstEnd + 1 ? lineStart
    : lineStart - (raw[lineStart - 2] === "\r" ? 2 : 1)
  const yamlText = raw.slice(firstEnd + 1, yamlEnd).replace(/\r\n/g, "\n")
  const body = lineEnd === -1 ? "" : raw.slice(lineEnd + 1).replace(/\r\n/g, "\n")
  const parsed = load(yamlText)
  const data = (parsed && typeof parsed === "object") ? (parsed as Record<string, unknown>) : {}
  return { data, body }
}

export function formatFrontmatter(data: Record<string, unknown>, body: string): string {
  const entries = Object.entries(data).filter(([, value]) => value !== undefined)
  if (entries.length === 0) {
    return body
  }

  // Quote strings so YAML syntax, implicit types, and trailing newlines survive conversion.
  const yaml = dump(Object.fromEntries(entries), { lineWidth: -1, forceQuotes: true }).trimEnd()
  return [`---`, yaml, `---`, "", body].join("\n")
}
