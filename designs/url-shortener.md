[Design index](../README.md) / URL shortener

# URL shortener

**Can a revoked link survive in a cache?**

Create expiring aliases and redirect visitors. Let an owner revoke a link. Exclude click attribution from the synchronous path.

## Requirements and load

**Target** — Keep p95 lookup under 60 ms and bound stale redirects to 30 seconds.

**Assumed load** — Two million creations/day and 100 reads per creation imply 2,315 redirects/s on average. Seven base62 characters offer about 3.52 trillion combinations.

## High-level design

```mermaid
flowchart TD
  N0["Browser"] --> N1["Redirect API"] --> N2["Cache"]
  N1 --> N3["Link database"]
  N4["Owner"] --> N5["Write API"] --> N3
  N5 --> N6["Invalidations"] --> N2
```

Generate random codes and retry unique-key conflicts. Cache the destination only until the earlier of expiry and a short absolute freshness deadline. Disable browser caching of redirects so revocation can take effect.

### Interface and state

- `POST /links and GET /{code}` — Accept an HTTPS destination and expiry. Creation returns 201 with code. Resolve to a 302 redirect, 410 on expiry or 404 for an unknown code.
- **Storage** — Unique index on code. Store owner, destination, expiry, version and disabled flag. Keep tombstones to avoid reassigning old aliases.

## Where the design can fail

A popular alias can overload a shard on expiry. Coalesce misses per process and jitter expiry downward. Enforce destination validation and abuse controls on creation.

**Failure drill** — A slow database read started just before revocation. It returns after the invalidation. Preserve a version fence and tie the entry lifetime to read start so this delayed fill cannot reset the freshness limit.

**Signals to watch** — Redirect p95, stale-version rejects, cache misses and hot keys.

## Interview follow-up

**Would permanent redirects be faster?**

Browsers could retain them after revocation. A revocable alias needs a fresh decision. Reserve permanent redirects for an immutable product.

[Back to all 25 designs](../README.md)
