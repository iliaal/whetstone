---
name: ia-react-frontend
class: language
description: >-
  React failure modes that types and unit tests miss: choices that outlive a refetch,
  late answers, cached errors, dates, focus. Use when writing, reviewing, or testing
  React or Next.js components, hooks, data fetching, Tailwind classes, or locale files.
  For visual design, use ia-frontend-design.
paths:
  - "**/*.tsx"
  - "**/*.jsx"
---

# React

The repository's own components, state library, and test runner decide form. Check React, Next.js, and library behavior against the installed version.

Follow the changed component through each case below that applies.

- **A stored choice after a refetch.** For every id, selection, draft, or snapshot in state: what is shown and what is submitted when new data removes, replaces, or settles the thing it points to? A fallback (`?? first`, `?? snapshot`, "create new") that silently changes what the button does is a defect. Reset the choice or ask again.
- **A late answer.** For every `await`, mutation callback, message, and timer that sets state, navigates, or shows a toast: can another record be open by then, the same one reopened, or the user already one step further? Compare the identity the request started with. "Still mounted" is not enough.
- **Two at once.** Double click, Enter plus click, a second row while the first is pending. One shared `isPending` or mutation observer reports only the latest call.
- **Loading, failed, and empty are three states.** TanStack Query keeps old `data` when a refetch fails, so `isError` alone must not replace good data, and `data === undefined` alone must not mean "loading". A lock, latch, or spinner needs a way out on failure and on cancel.
- **Closing and going back.** Check Escape, Back, the close button, and unmount during a pending save or upload: is the abandoned result still applied, and is unsaved work lost without warning?
- **Every variant the control can meet.** A file type, size limit, account type, or optional field that a sibling path handles and this one does not.
- **Dates.** `new Date('2026-07-04')` is midnight UTC, the evening before in the Americas. A pattern for `MM/DD` accepts 02/30, and `new Date()` rolls such a day into the next month.
- **Cache keys.** Everything that changes the answer belongs in the key, the tenant or account included.
- **Focus and layout.** Remounting, hiding, or replacing the focused element—or raw DOM moves such as `appendChild`/`insertBefore` (`moveBefore()` preserves focus)—drops focus to `body`. `overflow-x-auto` clips vertically; jsdom computes no layout, and hiding never moves focus.
- **Effects.** Use them for external systems, with cleanup. Derive values during render; put reactions to a click in the handler. A component defined inside another component remounts on every render.
- **Next.js.** Every Server Action is a public endpoint and checks access itself. Props to a client component are sent to the browser in full.
- **Tailwind.** Class names built from pieces (`text-${color}-500`) are not generated.
- **Locale files.** Keep placeholders and plural forms valid for the target language, and leave keys outside the task alone.
