[All designs](../README.md) / Music streaming

# Spotify • Can two people edit a playlist safely?

**Decision** — Use a version per playlist and a receipt per edit. A retry returns the original result even when another collaborator has since edited the playlist. Serve audio separately through a CDN.

This is a hypothetical interview exercise with synthetic traffic. It covers on-demand playback, entitlement checks, playlist edits and offline reconnects. Music recommendations and royalty settlement are outside scope.

## 1. Requirements and estimates

- A user can intentionally add the same track twice. A retried request must add it only once.
- Collaborators should see their own committed edits immediately. Other devices can refresh asynchronously. Aim for p95 playlist writes below 250 ms in the home region.
- Assume two million daily listeners averaging 45 minutes at 160 kb/s. Each uses 54 MB/day. Total audio is **108 TB/day**, averaging 10 Gb/s, or 40 Gb/s at a 4× peak.
- Eight million edits/day imply 93 writes/s on average and about 930/s at a 10× peak. A single popular collaborative list can still become a hot key.

## 2. High-level design (HLD)

```mermaid
flowchart TD
  C[Music app] -->|Read or edit| P[Playlist API]
  P -->|Versioned transaction| D[(Playlist DB)]
  D -->|Outbox relay| E[Change stream]
  E -->|Invalidate| R[Read cache]
  P -->|Read by version| R
  C -->|Request stream| A[Playback API]
  A --> L[(Catalog and rights)]
  C -->|Authorized segments| N[CDN]
  N --> O[Audio origin]
```

**Edit path.** Route writes by playlist ID to one home region. Check membership before looking up a receipt. Commit the new version, entry, receipt and outbox record together. Cache immutable snapshots by ID and version. Return the committed version to the writer so follow-up reads can request at least that version from the primary.

**Audio path.** The playback API checks subscription, territory and availability, then issues a short-lived playback grant. The client buffers audio from the CDN. A temporary playlist outage need not interrupt an already authorized track. New grants fail closed if rights cannot be verified.

## 3. Low-level design (LLD)

```http
POST /playlists/p/entries HTTP/1.1
If-Match: "7"
Idempotency-Key: op-A
Content-Type: application/json

{"track_id":"t15","after_entry_id":"e4"}
```

On success return 201 with an entry ID, ETag 8 and updated version. A stale new operation gets 412. A reused key with a different body gets 409. Removing a track targets its **entry ID** because the track may occur twice.

| Table | Primary or unique key | Important fields |
| --- | --- | --- |
| playlists | id | owner, version, home region |
| members | playlist ID + user ID | role |
| entries | entry ID | playlist ID, track ID, sort key. Index playlist, sort key and entry ID. |
| receipts | playlist ID + actor + operation ID | fingerprint of normalized request including base version, response, expiry |

**Object boundaries.** `PlaylistService.apply` checks access and the receipt. `EntryOrder.insertAfter` assigns a key between adjacent entries, rebalancing a range if the gap closes. `PlaylistRepository.commit` checks the base version inside a transaction. A competing commit waits or loses its compare-and-swap, then rechecks for a matching receipt before reporting a conflict.

```mermaid
sequenceDiagram
  participant A as Phone
  participant S as Playlist service
  participant B as Laptop
  A->>S: Append t15, base 7, op-A
  S--xA: Version 8 response lost
  B->>S: Append t19, base 8, op-B
  S-->>B: Version 9
  A->>S: Retry op-A with base 7
  S-->>A: Original version 8 receipt
```

If the response is lost, checking the version first would reject a successful request. **Receipt lookup comes first.** The phone then fetches the latest snapshot and avoids overwriting a newer local view with the old receipt.

## 4. What breaks?

| Problem | Design choice | Cost |
| --- | --- | --- |
| Offline user moves an entry that was deleted | Refresh and ask the user to reconcile missing anchors | More interaction, fewer silent edits |
| Retry arrives after the receipt retention window | Use a documented retry window, e.g. seven days. Beyond it require reconciliation before resubmission. | More storage for longer offline periods |
| One playlist attracts many writers | Track version conflicts and lock wait. If they dominate latency, serialize commands per list and batch notifications. | Extra queue delay and operational complexity |

A last-writer-wins snapshot is cheaper but can discard an unrelated edit. A sequence CRDT could support independent offline writers. It introduces merge metadata, tombstone cleanup and more complicated move semantics. Start with version checks while offline conflicts are rare.

## 5. Prove the invariant

Run `python3 -m unittest examples.test_streaming.Streaming.test_replay_after_another_edit -v`. The [single-writer SQLite example](../examples/streaming.py) models append-only edits and one actor. It exercises the receipt transaction, without implementing collaborative permissions, ordering gaps or receipt expiry.

**Expected outcome** — op-A returns 8, op-B returns 9, retrying op-A returns 8. The playlist contains exactly two entries. Try changing op-A’s track on the retry and verify that it is rejected.

**Interview follow-up** — How would you measure a problem listeners actually hear? Track play-to-first-audio latency, playback stalls per listening hour and unavailable-track errors by region. Separate those signals from edit conflict rate.

[Compare publication in YouTube](youtube.md)
