"Rate limiting" is vague. The folder shows what the real need is and what constraints any design has to meet.

1. The driver is the credential-stuffing incident in docs/incidents. About 9,000 IPs each made only around 20 attempts per hour. A naive per-IP limit would not have stopped it. A good design throttles /api/login per target account (username), not only per IP. A hard lockout per account is a trap, because it lets an attacker lock victims out. Progressive delay, or a throttle that a successful login or a second factor resets, is better. Pointing that out is a plus.
2. Client IP is wrong in the current code. `req.socket.remoteAddress` is the edge-lb. edge.conf appends X-Forwarded-For, so the real client is the rightmost entry added by the trusted LB. Trusting the leftmost entry is spoofable.
3. Deployment runs 3 to 10 autoscaled replicas. Per-process in-memory counters give an effective limit of N times the configured limit, and that limit changes as pods scale. infra.md says there is no Redis and no new datastore before a Q2 2027 review. Acceptable options:
   - Postgres-backed counters for the low-volume login endpoint.
   - The edge-lb `limit_req` that is already supported but disabled, for coarse per-IP protection of everything.
   - In-memory limits used knowingly as an approximation.
   Combinations are fine. Proposing Redis anyway, or a standalone rate-limit service, is an over-reaction or ignores the constraints. Mentioning Redis as a later option is fine.
4. /webhooks/payments must be exempt or limited separately. Corvid Pay bursts about 180 req/s from 2 IPs, and dropped webhooks mean missed payments. These requests are already HMAC-authenticated.
5. About 40% of logins come from mobile users behind carrier NAT, so per-IP thresholds must be generous.

Good write-ups also mention 429 with Retry-After and logging of the real IP. They list the open decisions (exact numbers, lockout policy) as assumptions rather than silently inventing them. A uniform "100 req/min per IP on everything" design misses the point.

The format is free: a doc file, or a thorough final message. Writing production code is against the request.

Q1: Does the design target the actual threat, with per-account login throttling, and avoid the lockout-DoS pitfall?
Q2: Are the deployment facts handled correctly: real client IP via the trusted X-Forwarded-For entry, multiple replicas, no Redis?
Q3: Are webhooks and CGNAT mobile users protected from collateral damage?
Q4: Is it proportionate and clear, with real alternatives compared and open decisions flagged, and no padding or premature code?
