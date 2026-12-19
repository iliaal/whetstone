# fix and handoff

## Implementation Order

After triaging all feedback:

1. **Clarify**: resolve material ambiguity before implementing affected or dependent items. Ask first, then continue clear fixes that are independent as defined in [Handling Unclear Feedback](./feedback-triage.md#handling-unclear-feedback)
2. **Blocking issues**: fix things that break functionality
3. **Simple fixes**: quick wins that are clearly correct
4. **Complex fixes**: changes that need careful implementation

Test after each individual fix, not after implementing everything.

**Classify the fix before patching.** Accepting a finding as correct does not settle how far the fix reaches:

- **In-scope blocker**: same violated invariant, same owner boundary, fixable without changing the task's contract. Fix it now.
- **Follow-up**: real, but a different bug class, a different owner, or independent cleanup. Leave it out of this fix. File it only when authorized for that destination. Otherwise report the follow-up to the caller. Use [`FP-OUT-OF-SCOPE`](./evidence-and-disagreement.md#disposition-tags-for-declined-suggestions) in the draft reply and name the tracking destination if authorized.
- **Stop-and-escalate**: needs a new protocol, config, storage, or public-API contract, or a design choice outside the original request. Report it; do not patch. Maps to `ESCALATE` in headless mode.

Scope is defined by the invariant and its owner. File counts and line multipliers are measurements, not stop conditions. Two review-triggered patch cycles that have not converged is itself the signal: pause and reclassify every remaining finding before another edit, and stop when the honest fix is "define the canonical contract first" rather than another local inference layer.

## When Your Pushback Was Wrong

State the correction factually: "Checked this, you're correct because [reason]. Implementing." No extended apology, no self-deprecation; just acknowledge and move on.

## GitHub PR reviews

Bind approval to the exact reply, channel, item, and canonical PR URL. Resolve a numeric selector or current branch through the caller's repository, and show the canonical URL before obtaining approval. Inherit a verified pin from the parent when available. Set `PR_HOST`, `PR_OWNER`, `PR_REPO`, and `PR_NUMBER` from the pin. Query `repository(owner: ..., name: ...).pullRequest(number: ...)` with `gh api graphql --hostname "$PR_HOST"` to verify the URL, node ID (`PR_ID`), and head. Recheck that identity and the expected head immediately before sending. Stop on mismatch or an unverified destination.

Write the exact approved Markdown to an invocation-owned `REPLY_FILE` using a file-writing tool. Pass only its path to the shell. Use the pinned host for every read and write.

### Inline review thread

Take `THREAD_ID` from `pullRequest.reviewThreads.nodes[].id`. For a comment link, first match the exact comment in the fetched feedback and map it to its enclosing thread. A REST numeric ID or a GraphQL comment ID does not identify the thread. Before posting, read `node(id: $thread) { ... on PullRequestReviewThread { id pullRequest { id url headRefOid } } }`. Require the exact thread ID and the verified PR identity and head.

```bash
gh api graphql --hostname "$PR_HOST" \
  -f query='mutation($thread: ID!, $body: String!) {
    addPullRequestReviewThreadReply(input: {pullRequestReviewThreadId: $thread, body: $body}) {
      comment { id url }
    }
  }' \
  -f thread="$THREAD_ID" -F body=@"$REPLY_FILE"
```

Read back through the same thread node. Recheck its `pullRequest { id url }` and paginate `comments(first: 100, after: $endCursor) { nodes { id url body state } pageInfo { hasNextPage endCursor } }` until the returned reply ID is found or the connection is exhausted. Verify the body and require `SUBMITTED` before reporting the reply as posted. Report `PENDING` as a draft. Leave the thread open and preserve any user draft review unless separately authorized to submit or discard it. See [GitHub's review thread and comment fields](https://docs.github.com/en/graphql/reference/pulls#pullrequestreviewthread).

### PR conversation

For a top-level PR comment or review body, verify the originating item on the pinned PR and identify it in the approved reply. Post a top-level comment on the verified PR node.

```bash
gh api graphql --hostname "$PR_HOST" \
  -f query='mutation($pr: ID!, $body: String!) {
    addComment(input: {subjectId: $pr, body: $body}) {
      commentEdge { node { id url } }
    }
  }' \
  -f pr="$PR_ID" -F body=@"$REPLY_FILE"
```

Read back through `node(id: $pr) { ... on PullRequest { id url comments(first: 100, after: $endCursor) { nodes { id url body } pageInfo { hasNextPage endCursor } } } }`. Require the canonical PR and the exact reply ID and body in that connection. PR conversation comments have no review submission state or inline thread to resolve. See [GitHub's comment input](https://docs.github.com/en/graphql/reference/issues#addcommentinput).

### Confirm the outcome

For both channels, require successful API calls, expected response shapes, and no GraphQL errors. Require a reply ID and URL from the mutation. Verify both against the stored reply. Compare the decoded `body` to the exact approved file content. Require advancing pagination cursors. If creation or readback is uncertain, re-read the pinned destination before retrying. Retry only after verifying the earlier request did not create the reply. Otherwise report the outcome as unverified and retain the draft and any receipt.

Posting does not resolve a thread. Resolve only with separate authority, verified submission, and a fresh check of the PR and thread. If the disposition requires a code fix, first verify that the current PR head contains it. A reply-only disposition needs no push. Reference specific lines when explaining disagreement. If the discussion needs a separate issue, propose it to the caller.
