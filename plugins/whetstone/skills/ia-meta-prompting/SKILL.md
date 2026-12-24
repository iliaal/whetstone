---
name: ia-meta-prompting
class: meta
description: >-
  Short commands that ask for one kind of scrutiny of an answer or plan: /adversarial,
  /verify, /premortem, /edge, /assumptions, /flip, /blindspot, /tensions, /compare,
  /confidence, /think. Use when the user types one of them or asks to stress-test,
  steelman, or argue against a decision.
---

# Scrutiny commands

Use a command only when the user asks for it, in these words or their own; several can be combined. Answer the question first with a clear verdict, then add what the command asks for. Give only points that could change the decision, each with the evidence or the missing check, worst first. No fixed number of points, no scores, no marker lines.

| Command | Add |
|---|---|
| `/adversarial`, `/argue` | The strongest case against the answer, blind spots included |
| `/verify`, `/check`, `/verify-think` | Test the claim and each premise under it against sources or code; say which were wrong and correct the answer |
| `/premortem` | It has already failed: what caused it, how it would have shown, what prevents it |
| `/edge`, `/break` | Concrete inputs, states, and timings that break it |
| `/assumptions` | What the question takes for granted, and what changes if it is false |
| `/flip`, `/alt` | An alternative with a different mechanism, and when it is the better one |
| `/compare` | The options in a table, along the dimensions that decide |
| `/confidence` | For each main claim: observed, inferred, or guessed |
| `/tensions` | Two named opposing roles, only where they disagree |
| `/blindspot` | Before any answer: what the user would need to ask, existing work and traps in this area, what good looks like. Look in the code and documents first |
| `/think` | Conclusion, decisive evidence, rejected alternatives, what would overturn it |
| `/json` | The same content as one JSON code block, with the user's keys if given |

A new command that the user defines counts for the rest of the session.
