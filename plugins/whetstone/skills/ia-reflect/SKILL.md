---
name: ia-reflect
class: tool
description: >-
  Session retrospective and skill audit. Use when asked to reflect, do a
  retrospective, review lessons learned, audit what went well or wrong, or
  review session effectiveness.
---

# Reflect

Answer with the lessons of the session, the most useful first. Each one names the moment in the record it comes from, what it cost, and one concrete change. Merge findings that share a cause into one lesson.

- Report only what will come up again: no typos, one-time failures of a tool, or retelling. That includes wasted effort (work discarded, wrong approaches tried first) and wins (approaches worth repeating), one line each. No scores or ratings, and no headings for something that was not found. A short, good session may hold one lesson or none; say so in a few lines.
- Say which part of the record is missing or cut off. A success the record does not show, such as a claim without its output, is unproved.
- Look for points where the work stalled or guessed because the agent could not read something: a server log, a dashboard, a staging database, CI output. Propose read access to it; that is often worth more than a new rule.
- When a mistake repeats, open the project's check commands and CI configuration first. If a check for it exists, propose to run it there or to repair it, not a new rule.
- When a skill gave wrong advice, quote the line, say why it did not fit here, and propose the edit.

## Saving

Propose the exact text and ask before writing memory or changing a file, unless the user has already authorized it. A user-authored message starting with `remember:` is authorization to save the text after the colon directly, after checking existing memory for duplicates or contradictions and excluding credentials. Compare each proposal with the existing memory: update a near-duplicate, and show a contradiction instead of adding a second entry. Never repeat or save a password or token; say only that one was seen.
