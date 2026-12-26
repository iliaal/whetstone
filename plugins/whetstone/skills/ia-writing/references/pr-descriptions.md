# Pull request descriptions

The reader decides whether to merge. Tell them what changes for users and callers, what could go wrong, and what was checked.

## Sizing matrix

Required fields and the project's template come first, for every size. Without a template:

| Change | Description |
|---|---|
| Typo, comment, dependency bump without behavior change | 1 sentence |
| Small fix or feature in 1-3 files | 2-6 sentences or a short list |
| New endpoint, multi-file feature or refactor | What it was, what it is now, what was left out on purpose |
| Migration, new module, subsystem rewrite | The same, plus rejected alternatives, what a wrong merge breaks and for whom, and whether a revert restores the old state |

## Content

- Title: the change as a user of the project would notice it. Keep a prefix the repository requires; put a tracker code last, in parentheses.
- Read the whole diff against the base, not the commit messages. Name every change in behavior, above all those the title does not suggest: changed defaults, errors handled differently, new files or permissions needed.
- Describe the result, not the way there. Abandoned attempts stay out.
- Testing: write only what was run and what it showed. Say plainly when there are no tests. Leave checks nobody has done as open checkboxes.
- If the pull request is part of a series, say what landed before and what follows, from what is already known. Do not search for a series.

## Limits

- Issue references only when the exact number appears in the request, the branch, a commit, or the tracker. `Fixes` only when the diff covers the whole issue; otherwise `Related to`.
- Bare `#123` in ordinary GitHub PR prose (outside code spans and code blocks) becomes a link to issue or PR 123 if it exists. Do not number things that way.
- A public description never names an open security hole's location, a customer, a person's address, or a secret. Write `open security finding (details reported privately)` and tell the user the details.
