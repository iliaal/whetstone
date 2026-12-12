# Issue Formatting & Creation

## Content Formatting

- [ ] Use clear, descriptive headings with proper hierarchy (##, ###)
- [ ] Put signatures, commands, and error output in triple backticks with language syntax highlighting (decisions, not implementation bodies)
- [ ] Add screenshots/mockups if UI-related (drag & drop or use image hosting)
- [ ] Use task lists (- [ ]) for trackable items that can be checked off
- [ ] Add collapsible sections for lengthy logs or optional details using `<details>` tags

## Cross-Referencing

- [ ] Link to related issues/PRs using #number format
- [ ] Reference specific commits with SHA hashes when relevant
- [ ] Link to code using GitHub's permalink feature (press 'y' for permanent link)
- [ ] Mention relevant team members with @username if needed
- [ ] Add links to external resources with descriptive text

## Code & Examples

````markdown
# Good example with syntax highlighting and line references


```typescript
// src/services/UserService.ts:42
function processUser(user: User): void {

  // Implementation here

}
```

# Collapsible error logs

<details>
<summary>Full error stacktrace</summary>

`Error details here...`

</details>
````

## AI-Era Considerations

- [ ] Account for accelerated development with AI pair programming
- [ ] Summarize relevant decisions from research. Include a prompt excerpt only if it is necessary and approved for the issue's audience.
- [ ] Note which AI tools were used for initial exploration (Claude, Copilot, etc.)
- [ ] Emphasize thorough testing given rapid implementation
- [ ] Document any AI-generated code that needs human review

## Issue Creation

Selecting Create Issue starts draft preparation. Use the caller's tracker preference or authorized `project_tracker` setting. If the tracker is unknown, ask which tracker and destination to use.

1. Resolve the exact destination and audience. For GitHub, use `gh repo view --json nameWithOwner,url,visibility` and compare that identity with the repository for `origin`. A fork clone can default to upstream. Present both identities when they differ and require approval of the selected destination. For Linear, resolve the workspace and team and retain the team ID for creation.
2. Prepare a separate, scoped issue body using the plan's goal, actionable criteria, and relevant technical evidence. Exclude secrets, personal data, private links, and unrelated research or transcript content. Review any proposed attachment under the same audience and exact-payload approval. Keep the local plan as the implementation artifact.
3. Present the exact destination, title, and body for approval unless the caller already approved those values and the create action. Use the harness's blocking question tool. Recheck the draft and destination immediately before posting and obtain approval again if either changed.
4. Send the approved title and body only. For GitHub, set `ISSUE_REPO` to the approved `HOST/OWNER/REPO`, including the host, and use the separately prepared body file:

   ```bash
   gh issue create --repo "$ISSUE_REPO" --title "$ISSUE_TITLE" --body-file "$APPROVED_BODY_FILE"
   ```

   For Linear, send the approved title and description to the verified team ID through the Linear tool or API.
5. Confirm the returned issue belongs to the approved destination and display its URL. If the create result is ambiguous, reconcile with the tracker before retrying. Keep implementation or review as a separate choice.
