import { expect, test } from "bun:test"
import { load } from "js-yaml"
import { formatFrontmatter, parseFrontmatter } from "./frontmatter"

function readFormattedData(data: Record<string, unknown>): unknown {
  const formatted = formatFrontmatter(data, "Body stays unchanged.\n")
  const end = formatted.indexOf("\n---\n", 4)
  expect(formatted.slice(end + 5)).toBe("\nBody stays unchanged.\n")
  const parsed = load(formatted.slice(4, end))
  expect(parsed).toEqual(parseFrontmatter(formatted).data)
  return parsed
}

test.each([
  "true", "false", "null", "~", "42", "0.5", "2026-10-06", "",
  "Review #123", "# heading", "*alias", "&anchor", "!tag", "@agent",
  "- item", "a: b", "[value]", "{value}", " leading", "trailing ",
  "---\nsecond", "first\nsecond", "first\nsecond\n", "first\nsecond\n\n",
])("frontmatter preserves string value %j", (value) => {
  expect(readFormattedData({ description: value })).toEqual({ description: value })
})

test("frontmatter preserves typed values and nested collections", () => {
  const data = {
    enabled: false,
    temperature: 0.5,
    missing: null,
    empty: [],
    tools: ["true", "Read #123", "line one\nline two", null, false, 42],
    metadata: { label: "null", tags: ["review", "fix"] },
    "key: with punctuation": "value",
  }
  expect(readFormattedData(data)).toEqual(data)
})

test("frontmatter omits undefined fields and leaves metadata-free bodies alone", () => {
  expect(readFormattedData({ name: "demo", description: undefined })).toEqual({ name: "demo" })
  expect(formatFrontmatter({}, "Body\n")).toBe("Body\n")
  expect(formatFrontmatter({ description: undefined }, "Body\n")).toBe("Body\n")
})

for (const newline of ["\n", "\r\n"]) {
  test.each(["|", ">"])(`frontmatter keeps indented separators in %s scalars (${JSON.stringify(newline)})`, (style) => {
    const raw = [
      "---", `description: ${style}`, "  before", "  ---", "  after",
      "enabled: true", "--- \t", "Run the command.", "",
    ].join(newline)
    expect(parseFrontmatter(raw)).toEqual({
      data: { description: style === "|" ? "before\n---\nafter\n" : "before --- after\n", enabled: true },
      body: "Run the command.\n",
    })
  })
}

test("an indented separator does not close otherwise unterminated frontmatter", () => {
  const raw = "---\ndescription: |\n  before\n  ---\n  after\n"
  expect(parseFrontmatter(raw)).toEqual({ data: {}, body: raw })
})


test.each(["---", "--- \t"])("frontmatter accepts a closing delimiter at EOF: %j", (delimiter) => {
  expect(parseFrontmatter(`---\nname: demo\n${delimiter}`)).toEqual({ data: { name: "demo" }, body: "" })
})

test.each([" ---", "    ---", "\t---"])("an indented opener is body text, not frontmatter: %j", (opener) => {
  const raw = `${opener}\nname: [\n---\nBody\n`
  expect(parseFrontmatter(raw)).toEqual({ data: {}, body: raw })
})

test.each(["---", "\uFEFF---", "--- \t"])("frontmatter opens at column zero: %j", (opener) => {
  expect(parseFrontmatter(`${opener}\nname: demo\n---\nBody\n`)).toEqual({ data: { name: "demo" }, body: "Body\n" })
})

test.each([
  ["---\n---", "", {}],
  ["---\r\n---\r\n\r\n", "\n", {}],
  ["---\nname: demo\r\n---\nfirst\r\nsecond\rthird\r\n", "first\nsecond\rthird\n", { name: "demo" }],
  ["\uFEFF--- \t\r\nname: demo\n---\u00a0\r\n---\nbody\n", "---\nbody\n", { name: "demo" }],
  ["---\nname: demo\n---\r", "", { name: "demo" }],
  ["---\nname: demo\r\n\r\n---", "", { name: "demo" }],
] as const)("frontmatter preserves exact body boundaries: %j", (raw, body, data) => {
  expect(parseFrontmatter(raw)).toEqual({ data, body })
})

test.each([
  "---",
  "--- ",
  "---\r\nname: demo\n  ---\r\nbody\r\n",
  "body\r\n---\nname: [\r\n---\n",
  "\uFEFF\uFEFF---\r\nname: demo\n---\r\n",
])("unrecognized or unterminated frontmatter keeps raw line endings: %j", (raw) => {
  expect(parseFrontmatter(raw)).toEqual({ data: {}, body: raw })
})

test("frontmatter keeps a long body with delimiter-like lines and mixed newlines", () => {
  const body = "## heading\r\n---\n  ---\r\nstandalone\rreturn\n".repeat(2000)
  expect(parseFrontmatter(`---\r\nname: demo\n---\r\n${body}`)).toEqual({
    data: { name: "demo" },
    body: body.replace(/\r\n/g, "\n"),
  })
})

test("frontmatter excludes the closing delimiter's preceding newline from YAML scalars", () => {
  expect(parseFrontmatter("---\r\ndescription: |+\r\n  one\r\n\r\n\r\n---")).toEqual({
    data: { description: "one\n\n" },
    body: "",
  })
})
