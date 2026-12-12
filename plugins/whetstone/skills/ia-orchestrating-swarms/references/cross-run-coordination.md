# Cross-Run Coordination

> When to read: designing a multi-agent pipeline that dedupes items across reruns by ID, or that serializes access to one shared resource (a checkout, a test database) across one-shot subprocesses and short-lived subagents.

## Identifier minting

**The orchestrator mints identifiers; workers never do.** Compute IDs in the merge step from model-independent fields. Model-authored titles, summaries, or hashes can vary across runs and duplicate the backlog. Let workers return raw tuples and echo a prior ID only when supplied. Use the same file, category, and nearby lines to locate possible prior matches. Reuse an ID only when the evidence identifies the same underlying issue and the same affected occurrence. Keep separate IDs when that match is ambiguous. Check each evidence quote against the cited file before persisting it.

## TTL lease file

For short-lived subprocesses coordinating access to one checkout or test database, keep a lease file across invocations. Serialize updates to the file with a lock. Record the session ID and expiry, then publish updates with an atomic rename. Use the acquiring shell's PID for diagnosis only, since that shell can exit while its workers still hold the resource.

Renew while work is active. Check expiry before holder equality and mark an expired claim stale. A paused holder can still resume, including partway through a mutation. Before takeover, require one of these controls:

- **Resource-level fencing.** Advance a monotonic ownership token and have the resource reject writes from earlier tokens. Enforce the token through the mutation or commit, including in-flight writes. Checking only the lease file before starting a command leaves a race.
- **Verified quiescence.** Confirm that the previous holder and any delegated or detached writers have stopped, and that pending writes have settled. Follow [worker recovery](./resilience-patterns.md#recovery-strategy) before reassigning work.

When neither control is available, keep the stale claim unresolved and use an independent resource for work that can continue.

## Deterministic right-of-way without a lock

**Independent sessions with no shared coordination server converge on the same yield decision by computing it identically.** When two uncoordinated sessions edit one repository and no orchestrator assigned ownership, a lease has nothing to lease. Instead, each side computes a symmetric overlap or risk signal both can evaluate from the same inputs (working-set file overlap, tree distance between touched paths), and breaks ties with a fixed order-independent rule: more progress, then earlier start, then stable id. Both sides read the same facts and apply the same rule, so they never pick the same move. Bound any resulting block to a single tool call, not the session, and fail open on any error: a broken detector must never halt work. This is a design principle for a hook or scanner, not something a prompt can enforce on its own.
