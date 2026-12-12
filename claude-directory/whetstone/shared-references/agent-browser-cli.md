# agent-browser CLI Reference

**ALWAYS use these Bash commands. NEVER use mcp__claude-in-chrome__* tools.**

Before using these examples, apply the [browser startup preflight](#browser-startup-preflight). Substitute the recorded invocation-owned session ID for `[session-id]` and add the selected config and environment to every call.

```bash
# Navigation
agent-browser --session "[session-id]" open "[url]"   # Navigate to URL
agent-browser --session "[session-id]" back           # Go back
agent-browser --session "[session-id]" close          # Close browser

# Snapshots (get element refs)
agent-browser --session "[session-id]" snapshot -i          # Interactive elements with refs (@e1, @e2, etc.)
agent-browser --session "[session-id]" snapshot -i --json   # JSON output

# Interactions (use refs from snapshot)
agent-browser --session "[session-id]" click @e1            # Click element
agent-browser --session "[session-id]" fill @e1 "text"      # Fill input
agent-browser --session "[session-id]" type @e1 "text"      # Type without clearing
agent-browser --session "[session-id]" press Enter          # Press key

# Screenshots
agent-browser --session "[session-id]" screenshot "[capture-dir]/[route-id]-[width]x[height]-[state-id]-[iteration]-viewport.png" # Viewport screenshot
agent-browser --session "[session-id]" screenshot --full "[capture-dir]/[route-id]-[width]x[height]-[state-id]-[iteration]-full.png" # Full page screenshot
agent-browser --session "[session-id]" scrollintoview "[selector]"   # Bring lazy content into view before capture
agent-browser --session "[session-id]" eval "[js-expression]"        # Readiness checks before a signoff capture; see browser-test-coverage.md

# Network (API evidence and per-state stubs)
agent-browser --session "[session-id]" network requests --type xhr,fetch    # Captured API requests; failed, aborted, or pending ones mean the state is incomplete
agent-browser --session "[session-id]" network requests --clear             # Clear before a new state's observation
agent-browser --session "[session-id]" network route "<api-pattern>" --body '<json>'  # Stub matching requests (empty or long-content state); cannot set a status code
agent-browser --session "[session-id]" network route "<api-pattern>" --abort          # Abort matching requests (network-failure state)
agent-browser --session "[session-id]" network unroute                      # Remove all stubs before the next state

# Headed mode (visible browser)
agent-browser --session "[session-id]" --headed open "[url]"      # Open with visible browser
agent-browser --session "[session-id]" --headed click @e1         # Click in visible browser

# Wait
agent-browser --session "[session-id]" wait @e1             # Wait for element
agent-browser --session "[session-id]" wait 2000            # Wait milliseconds
```

Allocate `[capture-dir]` as a fresh invocation-owned directory before saving screenshots or logs. Substitute its emitted absolute path literally in later calls. Include a unique route/component ID, exact viewport width and height, interaction state, and iteration in every screenshot and diagnostic filename. Increment the iteration when repeating that combination. Retain every variant for the caller. Record the actual dimensions and state beside each path. A viewport screenshot is not an element crop. Check installed command support against `agent-browser --help` and the [official debug commands](https://agent-browser.dev/commands#debug); mark unavailable log checks unverified instead of reporting zero.

## Browser startup preflight

1. Resolve the CLI from a trusted installation. Use an invocation-owned default config containing `{}` outside the target checkout, or an explicitly authorized, inspected config. Pass its absolute path with `--config` on every call. Use a controlled environment with only required OS and approved browser settings. Inherited browser and standard proxy variables can override config, including profile, restore or state, provider, attachment, proxy, executable, extension, plugin, and init-script settings. Apply the same environment on every call, including cleanup. [Configuration precedence](https://agent-browser.dev/configuration).
2. Generate one invocation-owned `[session-id]`, for example `ab-$(date +%s)-$$`, and pass `--session "[session-id]"` on every call. Start a fresh local context by default. For authorized login reuse, prefer loading an approved test `--state` in a fresh context or using an invocation-owned test profile copy. A persistent profile directory can be written during browsing. For versions that support restore keys, use `--restore-save never` from startup through close to preserve the source state. Record only nonsecret context evidence. [Session lifecycle](https://agent-browser.dev/sessions).
3. Before target navigation, inspect the effective launch in a fresh context opened on `about:blank`. For an authorized attachment, specify its verified endpoint and use supported strict `--pin-tab` from startup to bind an invocation-owned tab. Check the endpoint and bound tab, and recheck their identity before capturing evidence or mutating data and after reconnecting. If the tab binding is lost, report PARTIAL for affected cases. [Strict tab binding](https://agent-browser.dev/cdp-mode#tab-pinning).
4. Use `session info --json` where supported, plus process or profile evidence when needed, to confirm the intended launch or attachment, loaded state, and relevant overrides. A session name identifies the daemon and gives no proof of its profile or connection. Before testing protected behavior, verify an account- or role-specific marker on the authorized origin. Report PARTIAL if the effective context cannot be verified.
5. Close the invocation's session on exit, including after failure, using the same options. For an attachment, close only the verified invocation-owned tab and detach.

## Console and page-error evidence

Take snapshots immediately before each navigation or critical action and after its observed outcome. Replace `[before-or-after]` with the observation boundary. Retain both snapshots.

```bash
agent-browser --session "[session-id]" console --json > "[capture-dir]/[route-id]-[width]x[height]-[state-id]-[iteration]-[before-or-after]-console.json"
agent-browser --session "[session-id]" errors --json > "[capture-dir]/[route-id]-[width]x[height]-[state-id]-[iteration]-[before-or-after]-errors.json"
```

Read the event arrays from successful responses. Attribute new occurrences from the suffix only when the earlier array is an exact ordered prefix of the later one. Compare arrays, since identical messages may represent distinct events. If snapshots fail, or log reset, truncation, or a context change breaks the prefix, mark the affected check unverified. Keep preflight and between-step records. Count each event once and label overlapping or delayed events unattributed unless evidence links them to a step.

## File-to-Route Mapping

Use these patterns to find routes, then trace each changed component to the regions, dialogs, drawers, or widgets that render it. Track the route, rendering host, and affected state as separate fields because several placements can share a URL. If a tested placement represents omitted equivalents, record which placements it represents and why the changed behavior and layout constraints are equivalent.

| File Pattern | Route(s) |
|-------------|----------|
| `resources/views/users/*` | `/users`, `/users/:id`, `/users/new` |
| `src/controllers/SettingsController.ts` | `/settings` |
| `src/controllers/*.ts` | Pages using that controller |
| `src/components/*.tsx` | Pages rendering that component |
| `src/layouts/*` | All pages (test homepage at minimum) |
| `src/styles/*` | Visual regression on key pages |
| `src/helpers/*.ts` | Pages using that helper |
| `src/app/*` (Next.js) | Corresponding routes |

## Setup

```bash
# Check installation
command -v agent-browser >/dev/null 2>&1 && echo "Installed" || echo "NOT INSTALLED"

# Install if needed
npm install -g agent-browser && agent-browser install
```
