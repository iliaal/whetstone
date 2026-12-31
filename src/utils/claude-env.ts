// The references Claude Code expands; other text, such as `$VAR` or `${a.b}`, stays as written there.
export const ENV_REFERENCE = /\$\{([A-Za-z_][A-Za-z0-9_]*)(:-[^}]*)?\}/g
// Claude Code sets these itself, so other tools have no value for them.
const CLAUDE_CODE_VARS = new Set(["CLAUDE_PLUGIN_ROOT", "CLAUDE_PLUGIN_DATA", "CLAUDE_PROJECT_DIR"])
// Claude Code reads these credentials as empty in a remote server's url and headers; other tools would send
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

/** Whether another tool may read this variable for an MCP server, as Claude Code would. */
export function canReferenceVariable(variable: string, remote: boolean): boolean {
  return !CLAUDE_CODE_VARS.has(variable) && !(remote && WITHHELD_FROM_REMOTE.test(variable))
}
