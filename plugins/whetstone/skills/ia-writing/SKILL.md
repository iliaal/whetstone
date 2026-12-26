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

Do what was asked and no more: a proofread is not a rewrite, and an edited draft is not permission to post it. The user's instructions and the house style of the project outrank everything below.

- **Rewriting:** every fact, number, condition, and stated doubt survives, and nothing is added. If a statement looks wrong, keep it and tell the user.
- **Chat leftovers:** remove citation markers (`oai_citation`, `【…†source】`, `citeturn0search0`, `contentReference`) and tracking parameters such as `utm_source=chatgpt.com`. Keep the rest of the URL.
- **Proofreading:** correct clear errors only: spelling, grammar, punctuation, doubled words. Leave the variety of English, dashes, fragments, and tone alone. If a sentence cannot be understood, leave it and ask what it means.
- **Checking for AI tells:** quote each passage, name the pattern, and give the fix in a few words. Do not rewrite, score, or guess who wrote the text.

The file or answer holds only the finished text. Tell the user separately what they must check or decide.

## Special surfaces

- Pull request or merge request description: [pr-descriptions.md](./references/pr-descriptions.md).
- Changelog or README: [publication-surfaces.md](./references/publication-surfaces.md).
- Text that a model reads (prompts, tool descriptions, skill instructions): [machine-parsed-text.md](./references/machine-parsed-text.md).
