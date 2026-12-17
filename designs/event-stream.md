[Design index](../README.md) / Event streaming platform

# Event streaming platform

**Can you replay a partition without duplicating downstream results?**

Accept ordered events per account, retain data for 72 hours and support several independent consumer groups. Cross-account ordering is excluded.

## Requirements and load

**Target** — Acknowledge only after the configured replica quorum. Alert if processing falls more than five minutes behind.

**Assumed load** — 30,000 events/s at 1 KB implies 30 MB/s or 2.592 TB/day. Three days with three copies require 23.33 TB before compression and overhead.

## High-level design

```mermaid
flowchart TD
  N0["Producers"] --> N1["Partition leaders"] --> N2["Replica logs"]
  N1 --> N3["Consumer group"] --> N4["Sink DB"]
  N3 --> N5["Offsets"]
  N6["Controller"] --> N1
```

The leader appends and replicates each batch. A consumer processes records in partition order and commits the next offset after the sink commits. On reassignment the next consumer resumes at the durable position.

### Interface and state

- `POST /streams/{id}/events` — Require an account key, stable event ID and schema version. Return partition and offset after durable append.
- **Storage** — Hash account IDs to partitions. Persist offsets per group and partition. The sink keeps processed event IDs in the same transaction as its output.

## Where the design can fail

One high-volume account can saturate a partition. Split by sub-account only if the ordering guarantee permits it. Bound processed-key retention to at least the allowed replay horizon.

**Failure drill** — Crash after writing event 89 but before committing offset 90. Replay 89 on another worker. A unique processed ID should suppress the duplicate while the offset advances. Contrast with offset-first processing, which risks loss.

**Signals to watch** — Lag in seconds, under-replicated partitions and duplicate suppression count.

## Interview follow-up

**How do you handle a poison record?**

For strict order, pause the affected key and repair it. A dead-letter queue allows progress only when later records can be processed safely.

[Back to all 25 designs](../README.md)
