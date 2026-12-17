[Design index](../README.md) / Ride dispatch

# Ride dispatch

**What stops two riders from winning the same driver?**

Find nearby drivers, offer one trip and confirm acceptance. Allow location updates to lag while protecting assignment ownership. Pricing and maps are out of scope.

## Requirements and load

**Target** — Aim for a first offer within two seconds. At most one active trip per driver and rider request.

**Assumed load** — 120,000 drivers reporting every four seconds produce 30,000 updates/s. Keeping just a 120-byte latest position per driver needs 14.4 MB before spatial indexing.

## High-level design

```mermaid
flowchart TD
  N0["Driver"] --> N1["Location stream"] --> N2["Cell index"]
  N3["Rider"] --> N4["Matcher"] --> N2
  N4 --> N5["Offers"] --> N0
  N0 --> N6["Assignment API"] --> N7["Trip DB"]
```

Search nearby cells, remove stale locations, estimate approach time and issue short-lived offers. A transaction checks expiry and claims the driver and request together. Notify other candidates after commit.

### Interface and state

- `POST /offers/{id}/accept` — An authenticated driver supplies an offer version. A winning request returns its trip. Reject expired or conflicting offers with 409.
- **Storage** — Store driver availability and trip state in an authoritative regional database. Unique active assignments cover both driver and request.

## Where the design can fail

Dense cells produce too many candidates. Sample a bounded shortlist and expand outward only when necessary. A driver crossing a boundary keeps the same ownership shard until reassigned.

**Failure drill** — Driver D sees two offers during a network delay. The first acceptance commits, then its response disappears. Retrying that offer returns the same trip. Accepting the other returns conflict even if both offers appeared valid.

**Signals to watch** — Stale coordinates, acceptance conflicts, time to match and cancellation rate.

## Interview follow-up

**Why not lock the driver while computing distance?**

Routing is slow and failure-prone. Compute on snapshots and make the final claim short and atomic.

[Back to all 25 designs](../README.md)
