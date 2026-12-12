# Operational Patterns

Resume from the approved plan and its selected progress tracker. If one artifact serves both roles, keep state there. If the approval source is separate or read-only, read its approved revision and record progress in the tracker. Use `.plan/task_plan.md` only when the work selected the scratch format.

## Context Management Rules

| Situation | Action |
|-----------|--------|
| Starting new phase | Read the approved plan and selected tracker |
| Discovery changes the plan | Record it under the affected phase or decision in the selected artifact, subject to approval |
| After completing phase | Update status, verification result, and next step in the tracker |
| Image/PDF evidence must survive the turn | Record only the deciding observation under the affected phase |
| Resuming after gap | Read the approved plan and tracker, run `git diff --stat`, and reconcile actual vs planned state |
| Just wrote a file | Don't re-read it (still in context) |
| Error occurred | Record the error class and location in the tracker, redact secrets, tokens, and credentials, then read relevant files for state |

**Cut first vs protect.**

| Cut first | Protect |
|-----------|---------|
| Failed attempts and their output, once the conclusion is recorded | The task definition and acceptance criteria |
| Verbose tool output already summarized | The active error text under investigation |
| Superseded drafts, once the current version is written | The file currently being edited |
| Exploratory reads that produced nothing | Decisions, with their reasons |

Place task-critical content last in a brief or handoff. Models attend most reliably to the start and end of a context window and least to the middle (Liu et al., 2023, "Lost in the Middle"), so keep stable rules and specs early and the active task material last.

## Error Protocol

```
ATTEMPT 1: Diagnose root cause -> targeted fix
ATTEMPT 2: Different approach (different tool, library, method)
ATTEMPT 3: Question assumptions -> search for solutions -> update plan
AFTER 3 FAILURES: Escalate to user with what you tried
```

Never repeat the exact same failing action. Track attempts, mutate approach.

## Iterative Refinement

For high-risk or genuinely ambiguous plans, run one independent review against the original request and the plan. Revise only findings that expose a concrete gap. Run another review only after a material redesign. Seek approval only for unresolved choices that belong to the user.

## 5-Question Context Check

If you can answer these, your planning is solid:

| Question | Source |
|----------|--------|
| Where am I? | The tracker's next step, confirmed against per-phase status |
| Where am I going? | Remaining phases |
| What's the goal? | Approach section |
| What have I learned? | Decisions in the approved plan and affected phase notes in the tracker |
| What have I done? | Phase status and verification results in the tracker |

## Session Continuity & Traceability

**Intermediate outputs for long sessions.** Add a recovery artifact only when the selected tracker and working-tree diff cannot hold the needed state. For a scratch plan, use a numbered file under `.plan/`. Read the durable state when resuming after compaction or across sessions.

**Session continuity.** At session start or after compaction, resolve the recorded artifact identity before following its next step. Confirm the step against phase status and the working-tree diff. Refresh the next step whenever phase status changes. Before an interruption, record the stopping point, completed verification, and blockers that change the next action.

**SHA recording.** When an external tracker, review boundary, or multi-session handoff needs commit traceability, note the commit SHA inline: `- [x] Task 1.1 \`abc1234\``. Skip it when version control already makes the relationship obvious.

**Deviation documentation.** Record a deviation only when it changes a preserved decision, acceptance criterion, dependency, or next action. Do not log harmless implementation discoveries that the current diff already explains.
