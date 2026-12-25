mkdir -p "$1"; cd "$1"; mkdir -p docs src; git init -q
cat > src/ratelimit.py <<'X'
"""Token bucket per API key, kept in process memory."""
import time

RATE = 10          # tokens per second
BURST = 20
_buckets = {}


def allow(key, now=None):
    now = time.monotonic() if now is None else now
    tokens, last = _buckets.get(key, (BURST, now))
    tokens = min(BURST, tokens + (now - last) * RATE)
    if tokens < 1:
        _buckets[key] = (tokens, now)
        return False
    _buckets[key] = (tokens - 1, now)
    return True
X
cat > docs/adr-007-rate-limit.md <<'X'
# ADR 7: Move rate limiting to Redis

Status: proposed

## Context
`src/ratelimit.py` keeps one token bucket per API key in process memory (10 tokens per second, burst 20). Since we run four processes behind the load balancer, a client really gets up to four times the limit. Two customers noticed in October.

## Decision
Keep the token bucket and its numbers. Store tokens and time stamp per key in the Redis instance we already use for sessions, and update them in one Lua script so that the check and the write cannot interleave. Use the Redis server's clock (`TIME`), not the clocks of the application servers.

If Redis cannot be reached within 50 ms, fall back to the in-memory bucket with a quarter of the rate, and log it once per minute.

Keys expire 10 seconds after their last use.

## Consequences
- One Redis round trip per request, 0.4 ms at the 99th percentile in our network (measured on 3 November).
- The limit is enforced across processes, also while they are deployed one after another.
- `allow(key)` keeps its signature, so callers do not change.

## Rejected
- Sticky sessions: large customers share one address, and the load would be uneven.
- Limit at the load balancer: it cannot see the API key inside the signed request.
X
git add -A; git commit -qm init
