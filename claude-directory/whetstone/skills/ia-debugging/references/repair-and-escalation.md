# Special cases of a repair

## No test can reach the bug

A race, hardware, or a defect that only production data shows may have no test seam. For a race, first try a test hook that forces the ordering ([specialized-patterns.md](./specialized-patterns.md)). A test through a path that cannot fail for the real reason looks like coverage and is none: report the missing seam and what you checked instead.

## The defect is in text that a model reads

For a prompt, skill, or instruction file, a test that finds the new wording proves only that the edit landed. Run a model on the old and on the new text with the input that caused the trouble, several times each, and report the passes per text. If such a run costs money or needs access you do not have, say that the fix is unverified and name the run.

## Is the cause gone?

Name one nearby input that reaches the same bad state without touching the change. If there is one, the fix is at the wrong place. If the fix adds an early return, a skip, or a wider fallback, name what that path no longer does and which failures no longer show.

Before adding a check at every caller, look for a type, constructor, or helper that already makes the bad state impossible ([defense-in-depth.md](./defense-in-depth.md)).

## A fix that did not work

It can mean a wrong cause, an incomplete remedy, another trigger, or a build without the change. Find out which before the next attempt. If the same impossible conclusion comes up twice, stop reasoning and print the two values where they disagree.

Falsifying one trigger does not clear the mechanism, and a negative experiment counts only for what it covered.

## A tool seems broken

First look for a moved HEAD, a stale context, or a dirty tree. Report a defect in a tool only after reproducing it at a known commit.
