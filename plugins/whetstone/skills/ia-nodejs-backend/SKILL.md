---
name: ia-nodejs-backend
class: language
description: >-
  Node.js server failure modes that a plain read misses: who may call an endpoint, unknown
  outcomes, repeated requests, conditional writes, coercion, shutdown. Use when writing,
  reviewing, or testing server-side JavaScript or TypeScript: HTTP APIs, Lambda handlers,
  workers, Express, Fastify, Hono, NestJS, tRPC, or Bun servers.
paths:
  - "**/*.mjs"
  - "**/*.cjs"
---

# Node.js backend

The repository's own framework, structure, and test runner decide form. Check version-dependent behavior in the installed package.

Follow each changed endpoint and job through each case below that applies.

- **Who may call this?** Check the caller's right to this very record on every route. An `Origin` or `Referer` header, an id the client sends, or a value visible in a page or link proves nothing; anyone can send them with curl. Look at what a caller can overwrite, not only at what they can read.
- **Unknown is not failed.** After a timeout, a reset, or a 5xx, the email may be sent and the payment taken. Only a clear refusal counts as failed. Record the intent before the call, keep "unconfirmed" as its own state, and reconcile before sending again.
- **The same request again.** Retry it with the same input, and with one detail corrected. A guard whose key contains an editable detail lets the second one through. Build the key from the intent and claim it with one atomic write, not read then write.
- **Conditional writes.** A failed condition means that someone else changed the row, perhaps in a field that does not matter here. Swallowing it loses this write; retry from fresh data or report it. Check partial success when several writes belong together, and which one is left behind when the next fails.
- **Reads.** An eventually consistent read or index can miss the write just made. A scan or list call returns pages. Lists arriving late or in another order must not overwrite newer data.
- **Coercion.** `z.coerce.boolean()` turns `"false"` into `true`. `new Date('2024-02-30')` becomes March 1. Integers above 2^53 lose digits in the driver or in `JSON.parse`. Fastify's default Ajv options turn `null` into `0` or `""`, and with `additionalProperties: false` they drop unknown keys without an error.
- **Errors.** One rejected promise ends `Promise.all` while the others go on. A promise nobody awaits can end the process, or be frozen when a Lambda returns. Vendor errors carry request headers and tokens; do not log or return them whole.
- **Limits.** Every outbound call has a timeout shorter than the caller's. Bound body size, concurrency, and buffers (`write()` returning `false` means stop). A slow regex or synchronous loop blocks every request, and a timer cannot interrupt it.
- **Shutdown.** On SIGTERM stop accepting, finish what runs, then close pools. Kept-alive and WebSocket connections need closing too.
