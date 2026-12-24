---
name: ia-document-review
class: workflow
description: >-
  Reviews a plan, spec, ADR, or other document against the code and against
  itself: false claims, contradictions, missing decisions. Use when a document
  should be reviewed, refined, or approved before the next step. For exploring
  a new idea, use ia-brainstorming.
---

# Document review

A request for a review gets findings, not edits. When edits are allowed, correct wording and plain mistakes; decisions stay with the user.

## What to look for

- **False claims.** Check every statement about the existing system (paths, names, numbers, behavior) in the code. Cite `file:line` where they differ. In a long document, say what you did not check.
- **Contradictions** between sections, and requirements that rule each other out.
- **Arithmetic and limits.** Work out the durations, sizes, and rates the plan depends on.
- **Failure.** What happens on a crash, a second run, a rollback, or misuse by a stranger, also through existing code that the plan starts to rely on.
- **Open decisions** hidden behind words such as "probably" or "acceptable".

Do not report style, optional extras, or sections that a template would have. A good document deserves a short answer: say that it is ready.

## Answer

1. The verdict in one sentence: ready, ready after small corrections, or not ready.
2. The findings, most serious first. For each: what goes wrong, where, and the correction you recommend. Mark minor ones as minor.
3. The decisions only the user can make, each understandable without opening the document, with your recommendation.

Review in the conversation. Do not create a report file or start another round unasked.
