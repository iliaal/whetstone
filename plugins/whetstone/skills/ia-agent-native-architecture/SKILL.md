---
name: ia-agent-native-architecture
class: meta
description: >-
  Design agent-native applications where agents replace UI users as the primary
  actor. Use when designing MCP tools, agent-loop architectures, system prompt
  design, hooks policy, shared-workspace file patterns, or self-modifying agent
  systems.
---

# Agent-Native Architecture

## Working rules

- Keep authority, scope, approval, and runtime isolation in trusted orchestration; prompts alone cannot enforce them.
- Provide explicit completion and partial-progress signals, durable state, and observable action results.
- Validate capabilities with real tasks, including failure and interruption paths; do not infer improvement from elapsed usage.
- **Evaluate discovery from original inputs.** Replaying fixed candidates measures classification and cannot reveal candidates a changed search would miss or invent. Compare each variant with a fresh baseline on the same complete inputs, and judge unmatched outputs independently.
- **Calibrate decision gates per model.** A replacement model's confidence scores do not preserve the previous model's cutoff. Fit thresholds on a separate calibration set and verify them on untouched cases through the production path.

## Core principles

Explanations and tests: [core-principles.md](./references/core-principles.md).

| Principle | One-line test |
|-----------|--------------|
| **Parity** | Can the agent achieve every outcome the UI allows? |
| **Granularity** | Changing behavior means editing prose, not refactoring code |
| **Composability** | Can a feature be added by writing a new prompt, without new code? |
| **Emergent Capability** | Can the agent handle open-ended requests it wasn't designed for? |
| **Improvement Over Time** | Does the app work better after a month, even without code changes? |

## References

Read the one that fits the question and apply it to the user's case. Before implementing an architecture, go through [architecture-review-checklist.md](./references/architecture-review-checklist.md).

| Topic | Read |
|-------|------|
| New system | [architecture-patterns.md](./references/architecture-patterns.md); a minimal example: [quick-start.md](./references/quick-start.md) |
| Tools, MCP, CRUD | [mcp-tool-design.md](./references/mcp-tool-design.md); when to add a domain tool: [from-primitives-to-domain-tools.md](./references/from-primitives-to-domain-tools.md) |
| CLI for agents: output, exit codes, safety tiers | [cli-agent-interface.md](./references/cli-agent-interface.md) |
| Human approval of outbound sends | [operator-approval-loop.md](./references/operator-approval-loop.md); attestation: [durability-and-attestation.md](./references/durability-and-attestation.md) |
| Agent loop, completion, context limits | [agent-execution-patterns.md](./references/agent-execution-patterns.md) |
| System prompts | [system-prompt-design.md](./references/system-prompt-design.md) |
| Runtime state in prompts | [dynamic-context-injection.md](./references/dynamic-context-injection.md) |
| Files and shared workspace | [files-universal-interface.md](./references/files-universal-interface.md), [shared-workspace-architecture.md](./references/shared-workspace-architecture.md) |
| UI and agent parity | [action-parity-discipline.md](./references/action-parity-discipline.md) |
| Hooks | [hooks-patterns.md](./references/hooks-patterns.md) |
| Self-modification | [self-modification.md](./references/self-modification.md) |
| Product design | [product-implications.md](./references/product-implications.md) |
| Mobile | [mobile-patterns.md](./references/mobile-patterns.md), [mobile-storage.md](./references/mobile-storage.md), [mobile-execution.md](./references/mobile-execution.md), [mobile-cost.md](./references/mobile-cost.md) |
| Testing | [agent-native-testing.md](./references/agent-native-testing.md); evaluating hooks, skills, or prompt rules: [intervention-evaluation.md](./references/intervention-evaluation.md) |
| Refactoring, review | [refactoring-to-prompt-native.md](./references/refactoring-to-prompt-native.md), [anti-patterns.md](./references/anti-patterns.md), [success-criteria.md](./references/success-criteria.md) |
