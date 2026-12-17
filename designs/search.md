[Design index](../README.md) / Search autocomplete

# Search autocomplete

**How do you serve fresh suggestions without rebuilding on every keystroke?**

Return the top ten localized completions for a normalized prefix. Remove disallowed phrases quickly. Personalized ranking is outside scope.

## Requirements and load

**Target** — Target a 60 ms p95 service response and five-minute freshness for trends.

**Assumed load** — 5 million sessions/day with eight queries each is 463 requests/s on average. At 20× peak allow 9,260/s. Twenty million prefixes with ten 8-byte IDs require 1.6 GB before keys.

## High-level design

```mermaid
flowchart TD
  N0["Client"] --> N1["Suggest API"] --> N2["Prefix cache"]
  N1 --> N3["Snapshot index"]
  N1 --> N4["Trend overlay"]
  N5["Event stream"] --> N6["Aggregator"] --> N4
  N7["Builder"] --> N3
```

Debounce typing and cancel older requests. Merge snapshot and trend lists, remove duplicates and filter denied terms. Publish rebuilt snapshots by swapping an atomic generation pointer after a validation pass.

### Interface and state

- `GET /suggest?q=...&locale=...` — Accept a short normalized prefix. Return bounded suggestions and index generation. Reject oversized requests and avoid raw personal query logs.
- **Storage** — Use a compact immutable trie per locale with top IDs at popular nodes. Overlay time-decayed counters. Apply a live suppression list at response time.

## Where the design can fail

A hot one-character prefix can dominate traffic. Cache the ID list at the edge for a short window while checking suppression before rendering. Apply minimum cohort sizes to trend data.

**Failure drill** — Build generation 18 with a corrupt vocabulary. Canary checks detect empty results for known prefixes. Stop promotion and restore generation 17 while keeping the suppression list current.

**Signals to watch** — Empty result rate by locale, selection rate, stale generation age and p95 latency.

## Interview follow-up

**Why split snapshot from overlay?**

Immutable structures compress well and serve predictable reads. A small mutable overlay handles bursts without frequent global rebuilds.

[Back to all 25 designs](../README.md)
