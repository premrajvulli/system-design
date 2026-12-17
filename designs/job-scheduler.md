[Design index](../README.md) / Distributed job scheduler

# Distributed job scheduler

**Can a slow worker still write after its lease expires?**

Schedule recurring and one-off tasks. Support retries, cancellation and worker replacement. Exclude general DAG authoring.

## Requirements and load

**Target** — Start 99% of due jobs within 30 seconds. A superseded worker cannot commit a result.

**Assumed load** — Three million daily tasks average 35 starts/s. If 120,000 are due at midnight, draining them in 30 seconds requires 4,000 starts/s.

## High-level design

```mermaid
flowchart TD
  N0["User"] --> N1["Schedule API"] --> N2["Schedule DB"]
  N2 --> N3["Dispatcher"] --> N4["Work queue"]
  N4 --> N5["Worker"] --> N6["Result store"]
  N5 --> N2
```

Dispatchers claim due rows in batches and emit work through an outbox. Workers acquire attempt leases and renew during long tasks. Results are accepted only when the destination verifies the active attempt and lease.

### Interface and state

- `POST /schedules` — Provide recurrence, timezone and misfire policy. Return schedule ID. A cancel request marks future occurrences inactive.
- **Storage** — Use a unique schedule ID and scheduled UTC timestamp per occurrence. Index due time by shard. An increasing attempt number acts as a fencing token.

## Where the design can fail

Spread flexible jobs over time. Cap retries and isolate high-cost tenants. External side effects need their own idempotency keys because a lease cannot undo a request already sent.

**Failure drill** — Worker A holds attempt 4, pauses and loses its lease. Worker B acquires 5 and publishes. A resumes. Reject the write from 4 and verify the stored owner and output are still 5.

**Signals to watch** — Start lag, lease loss, retry saturation and stale writes rejected.

## Interview follow-up

**What if the target cannot check fencing tokens?**

Route writes through an adapter that can enforce them. If a remote write has an unknown outcome, reconcile before retrying.

[Back to all 25 designs](../README.md)
