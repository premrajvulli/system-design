[Design index](../README.md) / Instagram-style feed

# Instagram-style feed

**How does a celebrity publish without flooding the queue?**

Publish a post and fetch a chronological home feed with stable pagination. Honor blocks and private profiles at read time. Ranking and media upload are excluded.

## Requirements and load

**Target** — Target 250 ms p95 reads. Normal posts should appear in under a minute.

**Assumed load** — 1 million posts/day with 200 followers each produces 200 million inbox writes/day, about 2,315/s. One creator with 30 million followers adds 15% of a typical day in one burst.

## High-level design

```mermaid
flowchart TD
  N0["Author"] --> N1["Post service"] --> N2["Post store"]
  N2 --> N3["Fanout queue"] --> N4["Inbox"]
  N5["Reader"] --> N6["Feed API"] --> N4
  N6 --> N2
  N6 --> N7["Access rules"]
```

Push ordinary authors into follower inboxes asynchronously. Pull large creators on read and merge sorted lists. Recheck visibility before returning content. Backfill the result page after filtering blocked content.

### Interface and state

- `GET /feed?cursor=...` — Return post references sorted by server publish time and ID. Cursor encodes a high-water mark and the last seen pair.
- **Storage** — Store posts by creator and time. Inbox uses recipient and post ID for deduplication. Keep a follow graph separate from materialized views.

## Where the design can fail

Move a creator between strategies using an effective timestamp. During overlap, read both sources and deduplicate. Select a threshold from fanout cost and active reader ratios.

**Failure drill** — Block a creator after a post has entered 50,000 inboxes. A new request should filter it immediately even if background cleanup is behind. If access state is unavailable, omit protected posts.

**Signals to watch** — Fanout age, merge latency, per-page filtered count and missing post ratio.

## Interview follow-up

**Why can offset pagination duplicate posts?**

New writes move offsets. A cursor anchored to the last sort tuple avoids shifting earlier pages. Late arrivals may require a refresh.

[Back to all 25 designs](../README.md)
