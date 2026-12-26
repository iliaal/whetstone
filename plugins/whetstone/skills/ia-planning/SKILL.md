---
name: ia-planning
class: workflow
description: >-
  Software implementation planning with optional file-based persistence. Use
  when asked to plan, when unresolved architecture or scope decisions need a
  durable record, or when multi-phase implementation needs recovery state.
  For the full research-and-issue workflow, use the ia-plan command (/ia-plan
  in Claude Code).
---

# Planning

Write the smallest plan that lets the work go right. A small, clear change needs a few lines: which files change, how, and what could break. Leave out goal, phase, and assumption sections there. Write a durable plan only for phases that depend on each other or for work that must survive a break.

- Read the code, its tests, and the project's own commands first. Name concrete files, values, and commands.
- Let each phase end in something that runs, together with its tests. Put the decisions most likely to change on review first.
- Ask only about choices that change what the user gets. Decide the rest and say what was chosen.
- For significant new trust boundaries, auth, payments, or external APIs, plan a security threat-model review before the implementation, and put what it must settle into the plan.
- Never weaken a criterion to match unfinished code, and add no checks or structure nobody needs.
- If only a plan was asked for, stop after it. If the implementation is authorized too, go on.

## Continuing an existing plan

A ticked item is a claim: check it against the code before building on it. Untick what is not there and say so first. Continue in the same file and keep the status and the next step current. Never overwrite a plan with open items or close them silently; ask which plan counts.

## File format

Keep the project's own plan system if it has one. Otherwise use `docs/plans/` for a plan to be committed and `.plan/task_plan.md` for working state that is not. [plan-format.md](./references/plan-format.md) has the template; [init-plan.sh](./scripts/init-plan.sh) creates the scratch file.

## Read when it applies

- Sizing phases, writing tasks, deciding what to ask: [task-design.md](./references/task-design.md).
- Slices, checkpoints, a reference implementation, delegated execution: [execution-and-methodology.md](./references/execution-and-methodology.md).
- Deepening an existing plan: [plan-deepening.md](./references/plan-deepening.md).

If it is unclear what to build, use `ia-brainstorming` first.
