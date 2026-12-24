---
name: ia-python-services
class: language
description: >-
  Python failure modes that a plain read misses: patterns and prompts against real input,
  lost results, cleanup that throws, retries, async cancellation. Use when writing,
  reviewing, or testing Python services, workers, CLIs, asyncio or FastAPI code, parsers,
  or LLM pipelines, or when configuring uv, ruff, ty, or pytest.
paths:
  - "**/*.py"
  - "**/pyproject.toml"
---

# Python services

The repository's own layout, tools, and thresholds decide form.

Follow the changed code through each case below that applies.

- **Real input against a pattern, limit, or prompt.** For each changed regex, normalizer, classifier, or size rule, write down five ordinary inputs and three ugly ones and take them through it; run it when that is possible. Try a printed label glued to the value, other punctuation and spacing, blank, an unlisted synonym, a very long item. Ask both what it now wrongly accepts and what it drops.
- **Producer and checker must agree.** Compare the values a prompt, schema, or upstream service may send (null, an extra enum value, another type) with what the validator, the parser, and the next service accept. A legal answer that validation refuses uses up every retry.
- **More than the first one.** Code that reads one page, one match, one item, or the first N: what happens to the rest, and does anyone learn that something was left out? Duplicates that are really two entries must not collapse in a dict or set.
- **Missing is not empty, and blank is not negative.** An all-default model accepts `{}` as success. Require the field, and say what a blank result means to the receiver.
- **Cleanup that throws.** An exception in `finally`, `__exit__`, or a temp-file delete replaces the result or the original error.
- **One bad item.** A corrupt page, row, or file must not end the batch, unless that is intended. Check which exceptions the library really raises, not only the one that is caught.
- **Async.** `CancelledError` is not an `Exception`, so a rollback in `except Exception` is skipped. Keep a reference to every `create_task`. A blocking call stalls the whole loop. `gather` without `return_exceptions` leaves the siblings running after the first failure. New parallel work must share the existing limits on memory, connections, and rate.
- **Retries and timeouts.** Every network call has a timeout. Retry only transient failures, by the client's own exception classes: `httpx` errors are not the builtin `ConnectionError`. A timeout means the outcome is unknown, not that it failed. A repeated job must leave the same result as one run.
- **Order of steps.** A later filter or a late lookup can drop or undo what an earlier step set, and a step after a time-limited wait can run too late. Publish messages after the commit.
