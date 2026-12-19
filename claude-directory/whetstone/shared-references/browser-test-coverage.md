# Browser test coverage and capture readiness

## Existing coverage

After mapping routes and before page testing, read the project's existing automated tests for each affected route and classify each expected behavior:

- **Covered**: a test names the input and asserts the real outcome.
- **Stops at a mock**: a mock or stub of the network, backend, database, authentication, or a third party marks where that test's coverage ends; the behavior past it is not covered. Seeded data is not a mock.
- **Open**: no test asserts the behavior.

Render-check every affected route, but spend interaction effort on open expectations and on behavior past a mock.

For messages that disappear automatically, trigger each affected message and time how long the full text stays readable, excluding fades. Record the word count and whether users can pause dismissal or retrieve the message afterward. Compare with the product's timing requirement. A settled screenshot cannot establish reading time.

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

1. Confirm the selector identifies one intended region. Scroll its lazy-loaded images into view (`scrollintoview <selector>`), return to the capture position, then check the region again. Require one match and a visible region in the capture viewport.
2. Check the region's images with `eval`. Each needs `img.complete && img.naturalWidth > 0`. An image-free visible region passes this check.
3. Check with `eval` that no finite animation is still running. Exclude infinite decorative loops.

```bash
region_count=$(agent-browser --session "[session-id]" get count "[region-selector]") &&
  [ "$region_count" = 1 ] &&
  region_visible=$(agent-browser --session "[session-id]" is visible "[region-selector]") &&
  [ "$region_visible" = true ] &&
  pending_images=$(agent-browser --session "[session-id]" eval "(() => { const region = document.querySelector('[region-selector]'); if (!region) return null; const images = region.matches('img') ? [region] : [...region.querySelectorAll('img')]; return images.filter(i => !(i.complete && i.naturalWidth > 0)).length; })()") &&
  [ "$pending_images" = 0 ] &&
  active_animations=$(agent-browser --session "[session-id]" eval "document.getAnimations().filter(a => a.playState === 'running' && Number.isFinite(a.effect?.getComputedTiming().iterations)).length") &&
  [ "$active_animations" = 0 ]
```

Require this gate to exit successfully before a signoff capture. Check viewport intersection separately when the visual claim requires it. When a check fails or cannot run, mark the capture unverified and identify the failed condition.

For typography or layout signoff, wait within the check's deadline for [font loading to settle](https://developer.mozilla.org/en-US/docs/Web/API/FontFaceSet/ready). Verify the rendered face and weight when material, since settled loads can leave fallback fonts. Sample the required regions' bounds across successive reads and capture when they stabilize. Measure only geometry relevant to the claim, at a named state for intentional motion. A timeout or unavailable font or bounds check leaves the affected claim unverified.
