[Design index](../README.md) / Notification delivery

# Notification delivery

**Can retries respect an opt-out that happened after enqueue?**

Deliver transactional email, mobile push and optional marketing alerts. Respect preferences, deduplicate logical messages and expose delivery history. Exclude campaign authoring.

## Requirements and load

**Target** — Aim to submit 99% of urgent messages within 30 seconds. Recheck current consent before dispatch.

**Assumed load** — 12 million messages/day averages 139/s. A campaign of 1.2 million over ten minutes adds 2,000/s. At 50 sends/s per worker it needs at least 40 workers before headroom.

## High-level design

```mermaid
flowchart TD
  N0["Producer"] --> N1["Intake API"] --> N2["Outbox"]
  N2 --> N3["Priority queues"] --> N4["Channel worker"]
  N5["Preferences"] --> N4
  N4 --> N6["Provider"] --> N7["Callback store"]
```

Reserve capacity for urgent traffic. Apply channel quotas and read current preferences immediately before calling the provider. Use the same provider key on retry and store callbacks independent of arrival order.

### Interface and state

- `POST /notifications` — Provide logical message ID, recipient, purpose and template version. Acknowledge durable receipt with 202 and a status link.
- **Storage** — Unique key on tenant, recipient, message ID and channel. Store attempts, suppression reason and provider reference separately.

## Where the design can fail

A provider timeout after acceptance is ambiguous. Reconcile by provider reference. If the provider lacks deduplication, choose whether the cost of a duplicate exceeds the cost of a missed message for that category.

**Failure drill** — Queue a promotion for user 42. The user opts out during a backlog. Resume the worker and assert SUPPRESSED, zero provider requests and a durable reason. Define a separate policy for required account notices.

**Signals to watch** — Queue age by priority, provider acceptance, suppression counts and duplicate callbacks.

## Interview follow-up

**Can you guarantee exactly one email?**

You can control submission semantics up to the provider boundary. Inbox delivery and client behavior remain outside that transaction.

[Back to all 25 designs](../README.md)
