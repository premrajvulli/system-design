[Design index](../README.md) / E-commerce checkout

# E-commerce checkout

**What happens when stock expires after a card authorization?**

Checkout a cart, reserve inventory, authorize payment and issue an order status. Keep fulfillment separate. Use a single region for the inventory authority.

## Requirements and load

**Target** — Inventory never becomes negative. Return an order ID within 500 ms p95, with asynchronous final status.

**Assumed load** — 600 orders/s at peak and three lines/order require 1,800 line reservations/s. A 10-minute reservation window can hold 360,000 pending orders.

## High-level design

```mermaid
flowchart TD
  N0["Buyer"] --> N1["Checkout"] --> N2["Order DB"]
  N2 --> N3["Coordinator"] --> N4["Inventory"]
  N3 --> N5["Payments"]
  N3 --> N6["Fulfillment"]
```

Create the order and a durable event together. Reserve stock using a conditional decrement, authorize payment, confirm the hold, then capture. Only a confirmed capture can release fulfillment.

### Interface and state

- `POST /orders` — Send cart revision, customer-scoped operation key and payment reference. Return 202. GET /orders/{id} exposes progress.
- **Storage** — Order stores request fingerprint and state. Each stock hold uses order ID plus SKU. Deduplicate provider events by reference and event ID.

## Where the design can fail

On authorization failure release all holds. On capture uncertainty pause fulfillment and query the provider. Compensation actions must survive restarts and must be safe to repeat.

**Failure drill** — A hold expires before authorization arrives. The next buyer consumes the freed unit. Void the first authorization, keep the second reservation and show the first customer a failed order. Reconcile if the provider captured unexpectedly.

**Signals to watch** — Old pending orders, stock mismatch, authorization reversals and capture lag.

## Interview follow-up

**Would distributed transactions be easier?**

External gateways rarely share the database transaction. Durable steps and compensations reveal ambiguous states to operators.

[Back to all 25 designs](../README.md)
