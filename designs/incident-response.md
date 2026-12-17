[Design index](../README.md) / Incident response and recovery

# Incident response and recovery

**Can a duplicate alert trigger two recoveries?**

Correlate service failures, attach evidence, route decisions through policy and verify recovery. Limit the design to allowlisted actions. Model advice has no execution privilege.

## Requirements and load

**Target** — Record the decision behind every action. Reject missing, expired and mismatched approvals. Aim for initial triage within 60 seconds.

**Assumed load** — 10,000 targets sampled every 15 seconds yield about 667 observations/s. A 2% anomaly rate gives 13 alerts/s on average, with correlated bursts during shared failures.

## High-level design

```mermaid
flowchart TD
  N0["Sensors"] --> N1["Incident store"] --> N2["Evidence worker"] --> N3["Policy"]
  N2 --> N4["Advisory model"] --> N5["Reviewer"]
  N3 --> N5
  N5 --> N6["Action ledger"] --> N7["Worker"]
  N7 --> N8["Verifier"]
```

Group related observations under one incident and bind each proposed action to a specific resource. Require a reviewer for uncertain writes. A dispatcher checks the current resource version and health before invoking a restricted tool. Verify independently.

### Interface and state

- `POST /incidents/{id}/decisions` — A reviewer supplies expected revision, action fingerprint and decision. Return the updated state or reject a stale request.
- **Storage** — Scope a unique event ID to a tenant. Store immutable evidence reference, target revision, policy version, expiry and a unique operation key per action.

## Where the design can fail

Limit simultaneous actions per dependency group. When the outcome is unknown, check the target before considering another restart. A human denial or expired approval must stop the normal path.

**Failure drill** — An operator approves a retry on revision 7. A deployment replaces the resource with revision 8 before dispatch. Reject the old plan, fetch fresh evidence and require a new decision. Retain the rejection in the audit record.

**Signals to watch** — Unsafe actions, stale approvals, reopened incidents, recovery duration and operator overrides.

## Interview follow-up

**Why separate diagnosis from policy?**

A plausible explanation is insufficient authorization. Typed policy can be replayed against test cases, while the quality of a model recommendation needs a separate evaluation.

[Back to all 25 designs](../README.md)
