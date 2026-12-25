mkdir -p "$1"; cat > "$1/draft.md" <<'X'
# Unlocking the Next Chapter of Queue Reliability

In today's fast-paced world of distributed systems, reliability isn't just a feature — it's the foundation everything else is built upon. We're thrilled to share a transformative update to our job queue that fundamentally reshapes how work gets done.

Here's the thing: retries are hard. Not because the code is complex. Because failure is. Until version 3.4, a failed job was retried up to 25 times at a fixed interval of 30 seconds, which created a perfect storm of load on already struggling downstream services. During the 9 October incident, the billing worker sent roughly 41,000 requests to a payment API that was already down — a stark reminder that good intentions aren't enough.

Version 3.5 introduces a robust, seamless, and scalable exponential backoff mechanism. The first retry now happens after 5 seconds, each following delay doubles, and delays are capped at 15 minutes. The maximum number of attempts drops from 25 to 12. It's worth noting that jobs which set their own `retry_policy` are not affected by this change, underscoring our unwavering commitment to backwards compatibility.

We also believe — though we have only measured it on two of our eleven queues so far — that the new defaults cut the load during an outage by about 80%[oai_citation:2‡metrics]. We suspect the figure will be lower for queues with many short jobs.

There is one important consideration to navigate: a job that fails for more than roughly an hour and a half is now moved to the dead-letter queue, where previously it would have been given up after about 12 minutes and dropped silently. If you alert on the size of the dead-letter queue, raise the threshold before upgrading, ensuring a smooth transition for your team.

Upgrade instructions can be found in the [migration guide](https://docs.example.org/queue/3.5?section=backoff&utm_source=chatgpt.com). The old behaviour can be restored by setting `backoff: fixed` — but honestly, we don't know of a good reason to do so.

The future of reliable work isn't about never failing. It's about failing gracefully. And that's a journey we're excited to take with you.
X
