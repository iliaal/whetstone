# Browser test coverage and capture readiness

## Existing coverage

After mapping routes and before page testing, read the project's existing automated tests for each affected route and classify each expected behavior:

- **Covered**: a test names the input and asserts the real outcome.
- **Stops at a mock**: a mock or stub of the network, backend, database, authentication, or a third party marks where that test's coverage ends; the behavior past it is not covered. Seeded data is not a mock.
- **Open**: no test asserts the behavior.

Render-check every affected route, but spend interaction effort on open expectations and on behavior past a mock.

## Summary sections

Add these to the test summary:

```markdown
### Existing Coverage
| Route | Expectation | Test (file:line) | Classification |
|-------|-------------|------------------|----------------|

### Recommended Regression Tests
- [finding]: [location in the suite] - [what the test asserts]
```

Recommend a regression test for each live finding no existing test would catch, including a break that a mocked test passed over. Describe the test in text only; do not write it unless the caller's scope includes that.

## Capture readiness

Before the signoff viewport capture, confirm the captured region finished rendering:

1. Scroll lazy-loaded images in the region into view (`scrollintoview <selector>`), then return to the capture position.
2. Check those images with `eval`: each needs `img.complete && img.naturalWidth > 0`.
3. Check with `eval` that no finite animation is still running: filter `document.getAnimations()` to animations whose `playState` is `running` and whose effect timing has finite `iterations`; exclude infinite decorative loops.

```bash
agent-browser --session "[session-id]" eval "[...document.querySelectorAll('[region-selector] img')].filter(i => !(i.complete && i.naturalWidth > 0)).length"
agent-browser --session "[session-id]" eval "document.getAnimations().filter(a => a.playState === 'running' && Number.isFinite(a.effect?.getComputedTiming().iterations)).length"
```

Both counts must be 0. When a check fails or cannot run, mark the capture unverified and record which check failed.

For typography or layout signoff, wait within the check's deadline for [font loading to settle](https://developer.mozilla.org/en-US/docs/Web/API/FontFaceSet/ready). Verify the rendered face and weight when material, since settled loads can leave fallback fonts. Sample the required regions' bounds across successive reads and capture when they stabilize. Measure only geometry relevant to the claim, at a named state for intentional motion. A timeout or unavailable font or bounds check leaves the affected claim unverified.
