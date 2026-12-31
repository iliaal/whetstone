---
name: ia-writing
class: discipline
description: >-
  Plain prose for human readers: rewriting drafts that sound like a chatbot,
  proofreading, checking text for AI tells, and writing PR descriptions, commit
  messages, changelogs, READMEs, posts, and emails. Use when asked to write,
  rewrite, edit, humanize, or proofread text.
---

# Writing for people

The user's instructions and the project's house style outrank everything below.

- Keep every fact, number, condition, and stated doubt, and add none. If a statement looks wrong, keep it and tell the user.
- Remove chat leftovers: citation markers (`oai_citation`, `【…†source】`, `citeturn0search0`, `contentReference`) and tracking parameters such as `utm_source=chatgpt.com`. Keep the rest of the URL.
- Proofreading corrects clear errors only: spelling, grammar, punctuation, doubled words. If a sentence cannot be understood, leave it and ask what it means.
- The file holds only the finished text. Notes about the edit go in the message to the user.

Read when it applies:

- Pull request or merge request description: [pr-descriptions.md](./references/pr-descriptions.md).
- Changelog or README: [publication-surfaces.md](./references/publication-surfaces.md).
- Text that a model reads (prompts, tool descriptions, skill instructions): [machine-parsed-text.md](./references/machine-parsed-text.md).
