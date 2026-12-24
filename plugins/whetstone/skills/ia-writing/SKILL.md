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

## Rewriting a draft

- **Keep the content.** Every fact, number, condition, and stated doubt survives, and nothing is added. If a statement looks wrong, keep it and tell the user; do not correct it silently.
- **Delete what carries no content.** Slogans, scene-setting openings, forced contrasts ("not X, but Y"), sentences that only announce importance, and closing morals go away completely. Rewording one leaves the same empty sentence in plainer words.
- **Put first what the reader must know or do.** A warning that changes what they do belongs near the top.
- Name who does what, use one word for one thing, and keep the writer's own bluntness, humor, and doubt.
- Use commas, colons, or full stops instead of em dashes.
- Remove chat leftovers: citation markers (`oai_citation`, `【…†source】`, `citeturn0search0`, `contentReference`) and tracking parameters such as `utm_source=chatgpt.com`. Keep the rest of the URL.

## Proofreading

Correct clear errors only: spelling, grammar, punctuation, doubled words. Leave the variety of English, dashes, fragments, and tone alone. If a sentence cannot be understood, leave it and ask what it means.

## Checking for AI tells

Quote each passage, name the pattern, and give the fix in a few words. Do not rewrite, score, or guess who wrote the text.

## Delivery

The file or answer holds only the finished text, with no notes about the edit. In the message to the user, say what they must check or decide; do not list every change.

## Special surfaces

- Pull request or merge request description: [pr-descriptions.md](./references/pr-descriptions.md).
- Changelog or README: [publication-surfaces.md](./references/publication-surfaces.md).
- Text that a model reads (prompts, tool descriptions, skill instructions): [machine-parsed-text.md](./references/machine-parsed-text.md).
