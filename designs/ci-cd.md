[Design index](../README.md) / CI/CD platform

# CI/CD platform

**Can an older pipeline accidentally replace a healthy release?**

Test untrusted changes, build immutable artifacts and promote reviewed revisions through staging and production. Exclude source code hosting.

## Requirements and load

**Target** — No production credentials in pull-request jobs. Detect a broken canary within five minutes of sufficient traffic.

**Assumed load** — 2,400 builds/day at six minutes each consume 14,400 runner-minutes, averaging ten busy slots. A 5× sustained peak requires 50 slots before startup overhead.

## High-level design

```mermaid
flowchart TD
  N0["Git event"] --> N1["Job scheduler"] --> N2["Isolated runners"] --> N3["Artifact registry"]
  N3 --> N4["Promotion gate"] --> N5["Deployment controller"]
  N5 --> N6["Canary"]
  N7["Metrics"] --> N4
```

Separate untrusted test runners from release builders. Promote one verified digest. The controller compares desired generation, rolls out to a small slice and evaluates error and latency against control traffic. Record rollout history.

### Interface and state

- `POST /environments/{name}/releases` — Supply an approved artifact digest and expected generation. Return a release ID. Reject obsolete generations before deployment.
- **Storage** — Immutable build records link source commit, test evidence, provenance and image digest. Each environment stores desired digest, generation and observed state.

## Where the design can fail

A sparse canary can look perfect because no one used it. Require a minimum sample size and known synthetic checks. Pause on missing telemetry. Keep rollback compatible with database schema changes.

**Failure drill** — Revision A builds slowly. B becomes healthy at generation 12. A finishes expecting 11. Reject A and preserve B. Rolling back deliberately requires a new approved generation targeting the earlier digest.

**Signals to watch** — Queue delay, deployment failure rate, time to restore and stale promotions.

## Interview follow-up

**Would branch protection alone solve this?**

It governs what can merge. Completion order is a separate problem requiring a guarded deployment transition.

[Back to all 25 designs](../README.md)
