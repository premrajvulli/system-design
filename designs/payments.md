[Design index](../README.md) / Payment ledger

# Payment ledger

**How do you retry a transfer without moving money twice?**

Transfer funds between two accounts in the same currency and region. Keep an auditable ledger. Exclude card networks, foreign exchange and external settlement.

## Requirements and load

**Target** — Debits and credits must balance. No negative available balance. Target 99.95% availability and favor correctness during partitions.

**Assumed load** — 250 transfers/s generate 500 ledger entries/s. At 200 bytes each this is 8.64 GB/day before indexes, balances, backups and replicas.

## High-level design

```mermaid
flowchart TD
  N0["Client"] --> N1["Transfer API"] --> N2["Ledger DB"]
  N2 --> N3["Outbox"] --> N4["Statement projector"]
  N4 --> N5["Read store"]
  N6["Auditor"] --> N7["Reconciliation"] --> N2
```

Validate ownership and the amount, then claim the idempotency key. Inside one database transaction lock both balances, check available funds, write balanced postings and update balances. Commit the response receipt and outbox event too.

### Interface and state

- `POST /transfers` — Send source, recipient, integer minor units and a scoped request key. Return the original transfer on replay and a conflict on key mismatch.
- **Storage** — Unique payer plus key stores request hash and result. An immutable journal links two signed entries to one transfer ID. Lock account rows in stable order.

## Where the design can fail

A popular merchant account serializes many credits. Measure lock wait before introducing sharded credit collection. Keep statements asynchronous and disclose their freshness.

**Failure drill** — Commit a 500-unit debit and credit, drop the HTTP response, then retry. There must be exactly two ledger rows totaling zero, one receipt and one transfer ID. A reversal is a separate linked transaction.

**Signals to watch** — Unbalanced batches, receipt conflicts, lock waits and reconciliation differences.

## Interview follow-up

**Can a stale replica authorize a debit?**

No. It can display a dated statement but the available balance check belongs in the write transaction.

[Back to all 25 designs](../README.md)
