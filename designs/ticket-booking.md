[All designs](../README.md) / Reservations

# Ticket booking • Two buyers want the same seat

**Decision** — The database owns the seat. A short hold expires according to the database clock. A late successful payment triggers reconciliation instead of taking a seat from a new buyer.

This exercise assumes assigned seating, one seat per transaction and an external payment provider. Exclude resale, seat bundles and dynamic pricing.

## 1. Requirements and estimates

At most one confirmed booking can exist for each show and seat. Availability displays may lag. The write path must reject a conflicting claim. For 60,000 arrivals in 30 seconds, budget 2,000 visitors/s. With four reads per visitor and a 20% hold attempt rate, model 8,000 reads/s and 400 claims/s. Contention on a few seats matters more than average database capacity.

## 2. High-level design (HLD)

```mermaid
flowchart TD
  U[Buyer] --> G[Admission control]
  G --> A[Booking API]
  A -->|Read seat map| C[Cache]
  A -->|Conditional hold| D[(Seat and payment DB)]
  A --> P[Payment service]
  P -->|Callback| W[Callback handler]
  W --> D
  D -->|Outbox| N[Ticket or refund worker]
```

Cache a seat map by show. Recheck availability on the primary for every claim. Commit the hold before requesting payment. Never keep a seat row locked while waiting for an external payment provider.

## 3. Low-level design (LLD)

- `POST /shows/{id}/holds` takes a seat and request ID. A matching replay returns the original hold. Return 409 when the seat is taken.
- `POST /holds/{id}/checkout` validates the buyer and hold expiry. Use the hold ID as the payment attempt key for this single-attempt design.
- `POST /payments/events` verifies the provider event, payment reference, currency and amount. Store a unique event ID. Acknowledge only after durable handling.

```mermaid
stateDiagram-v2
  [*] --> Available
  Available --> Held: claim succeeds
  Held --> Available: expires or cancels
  Held --> Booked: matching paid hold
  Booked --> [*]
```

The seat table has primary key `(show_id, seat_id)`. Record immutable hold history separately with hold ID, buyer, expected amount and attempt status. Enforce a unique booking per seat and show. The following SQL sketch uses bound parameters.

```sql
UPDATE seats
SET state = 'HELD', hold_id = :new_id, expires_at = :deadline,
    version = version + 1
WHERE show_id = :show AND seat_id = :seat AND version = :observed
  AND (state = 'AVAILABLE' OR
       (state = 'HELD' AND expires_at <= CURRENT_TIMESTAMP))
RETURNING version;
```

`HoldService.claim` creates the deadline from database time and records the hold and request receipt inside the same transaction. If no row changes, refresh the seat. `PaymentHandler.confirm` updates only a matching, unexpired hold under a row lock. Write the ticket event atomically. If already booked by this payment, return its receipt. On a different expired attempt, enqueue one refund keyed by payment ID.

## 4. Race to rehearse

| Time | Event | Required outcome |
| --- | --- | --- |
| 10:00 | A obtains a two-minute hold at version 7 | Version becomes 8 |
| 10:02 | B reads 8 and claims after expiry | Version becomes 9 |
| 10:03 | A’s payment succeeds late | B keeps the hold. A’s refund is queued. |
| 10:04 | A’s event arrives again | One refund in total |

Track hold conflict rate, age of unreconciled charges, refund retries and ticket issuance lag. If the database loses quorum, pause claims while cached seat maps remain readable.

**Interview follow-up** — Does a waiting room guarantee correctness? It limits load and improves fairness. The conditional update and unique constraint still decide the winner. Compare an optimistic write with explicit row locking when conflicts dominate.
