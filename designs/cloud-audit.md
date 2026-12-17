[Design index](../README.md) / Cloud security event pipeline

# Cloud security event pipeline

**How do you detect a missing audit stream?**

Collect AWS and GCP audit events in a separate security account, normalize identities and alert on unexpected privilege changes. Automated access revocation stays out of scope.

## Requirements and load

**Target** — Target alerting within five minutes of ingestion. Retain immutable raw evidence and surface source gaps separately from quiet periods.

**Assumed load** — 300 accounts averaging 40 events/s generate 12,000 events/s. A 1 KB event gives 1.04 TB/day, roughly 31 TB for 30 days before compression.

## High-level design

```mermaid
flowchart TD
  N0["Cloud audit sources"] --> N1["Collector"] --> N2["Protected archive"]
  N1 --> N3["Queue"] --> N4["Normalizer"] --> N5["Detection rules"]
  N5 --> N6["Case store"]
  N7["Account inventory"] --> N8["Coverage check"] --> N6
```

Use short-lived workload identities and write-only delivery roles. Store the raw event before acknowledging collection. Normalize account, principal, action and scope. Reprocess newly supported schemas from the archive without duplicating findings.

### Interface and state

- `GET /coverage?account=...` — Authorized reviewers see last verified delivery, expected sources, lag and gaps. Keep raw evidence behind separately audited access.
- **Storage** — Use provider, account, region and event ID for deduplication. Retain source timestamps and ingestion timestamps. Link derived findings to the immutable object and version.

## Where the design can fail

A quiet workload can look like a broken collector. Compare expected account inventory with delivery health and periodic approved test events. Monitor each source independently of findings.

**Failure drill** — Pause delivery from one test account while the rest remain healthy. Coverage must turn stale, create one case and clear only after fresh evidence arrives. Replaying the gap must not duplicate alerts.

**Signals to watch** — Coverage percentage, age by source, parse rejection rate and duplicate finding count.

## Interview follow-up

**What if the workload account is compromised?**

Keep retention controls and detection roles in a separate administrative boundary. Alert on changes to delivery configuration through an independently managed path.

[Back to all 25 designs](../README.md)
