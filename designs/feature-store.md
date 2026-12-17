[Design index](../README.md) / ML feature store

# ML feature store

**Will training data accidentally contain the future?**

Compute historical and low-latency features for an incident classifier. Support backfills and time-correct joins. Training the model is a separate concern.

## Requirements and load

**Target** — Target p95 online reads below 20 ms. For every training row, features must have been knowable at prediction time.

**Assumed load** — 5 million entities × 40 numeric features × 8 bytes = 1.6 GB of values per snapshot. Hourly full snapshots would total 38.4 GB/day before keys and timestamps.

## High-level design

```mermaid
flowchart TD
  N0["Event stream"] --> N1["Feature job"] --> N2["Historical store"]
  N1 --> N3["Online store"]
  N2 --> N4["Training join"]
  N3 --> N5["Inference API"]
  N6["Feature catalog"] --> N1
```

Use the same versioned transformations for batch and online paths. During training, filter both event time and availability time to the prediction cutoff. Among eligible rows choose the latest effective observation and revision.

### Interface and state

- `GET /entities/{id}/features?set=v3` — Return values, timestamps and definition version. Mark stale or missing features explicitly. Training jobs request an as-of timestamp per example.
- **Storage** — Index history by entity, feature version, event time and available time. Keep online state by entity and version with a conditional newer-event update.

## Where the design can fail

Late arrivals must not overwrite a more recent online value. Rebuild corrections in a new materialization and compare before switching the active pointer. Keep a defined missing-value policy per model.

**Failure drill** — A reading occurred at 09:00 but arrived at 10:15. A 10:00 training example cannot see it. A join using only event time would leak it. Test both the 10:00 and 10:20 examples.

**Signals to watch** — Feature age, missing rate, offline-online disagreement and late arrival counts.

## Interview follow-up

**Why not just use the latest values for training?**

They may include events after the outcome. That gives optimistic offline results and a gap when predictions run live.

[Back to all 25 designs](../README.md)
