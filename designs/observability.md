[Design index](../README.md) / Centralized logs and metrics

# Centralized logs and metrics

**How will monitoring survive a 20× error spike?**

Collect service metrics and searchable logs, alert on customer impact and enforce tenant separation. Exclude a complete tracing backend.

## Requirements and load

**Target** — Page within two minutes of sustained errors. Preserve critical telemetry during downstream overload.

**Assumed load** — 2,000 pods at 10 lines/s and 500 bytes/line generate 10 MB/s, or 864 GB/day. A 20× burst lasting one minute generates 12 GB before compression.

## High-level design

```mermaid
flowchart TD
  N0["Applications"] --> N1["Node collector"] --> N2["Buffer"] --> N3["Log index"]
  N2 --> N4["Object store"]
  N0 --> N5["Metrics scraper"] --> N6["Time series DB"]
  N6 --> N7["Alert manager"]
  N8["Dashboard"] --> N3
```

Redact structured secrets before buffering. Separate alerting metrics from bulk logs so an unavailable index does not silence alerts. Query the hot index for recent incidents and archive older payloads in cheaper storage.

### Interface and state

- `POST /logs/batches` — Accept a tenant-bound batch identifier and compressed events. Acknowledge durable receipt or return a retry interval.
- **Storage** — Use cluster, namespace, service and severity as bounded labels. Keep request identifiers inside the payload. Partition cold objects by tenant and hour.

## Where the design can fail

Apply tenant quotas and bounded disk buffers. Shed debug records first with explicit drop counts. Never sample required audit records silently. Give audit data a separate durable route.

**Failure drill** — Disable indexing during a synthetic error burst. The service error-rate alert should fire using the independent metric path. Recover the index and verify backlog drains without exhausting collector disks.

**Signals to watch** — Dropped records by class, buffer fill time, label cardinality and alert delay.

## Interview follow-up

**Why avoid a request ID as a metric label?**

Its unbounded population creates a new time series for nearly every request. Use exemplars or link the request ID to logs.

[Back to all 25 designs](../README.md)
