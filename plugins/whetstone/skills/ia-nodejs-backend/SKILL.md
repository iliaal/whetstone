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

Follow the repository's own framework, structure, and test runner. Check version-dependent behavior in the installed package.

Follow each changed endpoint and job through each case that applies.

- **Who may call this?** Check the caller's right to this record on every route. An `Origin` or `Referer` header, an id the client sends, or a value visible in a page or link proves nothing. Check what a caller can overwrite, not only read.
- **Unknown is not failed.** After a timeout, a reset, or a 5xx, the email may be sent and the payment taken. Only a clear refusal counts as failed. Record the intent before the call, keep "unconfirmed" as its own state, and reconcile before sending again.
- **The same request again.** Retry with the same input, and with one detail corrected. A guard whose key contains an editable detail lets the second one through. Build the key from the intent and claim it with one atomic write, not read then write.
- **Conditional writes.** A failed condition means another writer, an already-applied retry, a missing row, or a violated rule. Read the current row before retrying or reporting; check partial multi-write failure.
- **Reads.** An eventually consistent read or index can miss the write just made. A scan or list call returns pages. Lists arriving late or in another order must not overwrite newer data.
- **Coercion.** `z.coerce.boolean()` turns `"false"` into `true`. `new Date('2024-02-30')` becomes March 1. Integers above 2^53 lose digits in the driver or in `JSON.parse`. Fastify's default Ajv options turn `null` into `0` or `""`, and with `additionalProperties: false` they drop unknown keys without an error.
- **Errors.** In a batch, report a bad record and go on, unless it makes every record doubtful. Answer and test a body that breaks off. One rejected promise ends `Promise.all` while the others go on. A promise nobody awaits can end the process, or be frozen when a Lambda returns. Vendor errors carry request headers and tokens; never log or return them whole.
- **Limits.** Every outbound call has a timeout shorter than the caller's. Bound body size, concurrency, and buffers (`write()` returning `false` means stop). A slow regex or synchronous loop blocks every request, and a timer cannot interrupt it.
- **Shutdown.** On SIGTERM stop accepting, finish what runs, then close pools. Close kept-alive and WebSocket connections too.
