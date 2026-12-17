[Design index](../README.md) / Distributed rate limiter

# Distributed rate limiter

**How strict is a global limit when regions lose contact?**

Protect a paid API by tenant and route. Allow a short burst, refill gradually and return a retry interval. Billing reconciliation stays outside the path.

## Requirements and load

**Target** — Add less than 5 ms p99 locally. Never spend a granted token twice.

**Assumed load** — 60,000 requests/s across 300 gateways implies 200 checks/s each on average. Ten million active keys at 80 bytes need 800 MB before store overhead.

## High-level design

```mermaid
flowchart TD
  N0["Client"] --> N1["API gateway"] --> N2["Regional counter"]
  N1 --> N3["Application"]
  N4["Quota allocator"] --> N2
  N5["Policy DB"] --> N4
```

Grant regions disjoint portions of a fixed window budget. Inside each portion a token bucket shapes bursts. Check both the remaining allocation and the bucket in one transaction before forwarding.

### Interface and state

- `POST /check` — Authenticated tenant, route and cost yield an allow decision or 429 with Retry-After. Reject nonpositive costs.
- **Storage** — Keep balance and last refill under tenant, route and window. One atomic operation advances time, caps the balance at capacity and deducts only when sufficient.

## Where the design can fail

A million cold keys can arrive together. Bound TTLs and avoid early eviction of active counters. Releasing a key before its window closes can manufacture quota.

**Failure drill** — Region A has spent 55 of its 60 grants when the allocator disappears. Region B has 40. A may accept only five more even if B is idle. A new allocation needs a new epoch and the old window must expire.

**Signals to watch** — Allocation utilization, rejection rate by tier and counter latency.

## Interview follow-up

**Why not one global counter?**

It simplifies accounting but adds cross-region round trips. Use it for low-volume hard caps. Accept stranded capacity when latency matters more.

[Back to all 25 designs](../README.md)
