[All designs](../README.md) / Video streaming

# YouTube • When is a video safe to publish?

**Decision** — Upload directly to object storage. Publish a versioned manifest only after every required rendition has a verified, durable output. Keep playback independent of the processing queue.

This is a hypothetical interview design. All numbers are assumptions. Scope covers resumable upload, processing and adaptive playback. Live streaming, ads and recommendations are separate problems.

## 1. Requirements and estimates

- A lost network connection should cost at most the unfinished upload part.
- A viewer should never receive a manifest for an incomplete generation. Target p95 time to first frame below two seconds on a supported network.
- Assume 100,000 uploads/day averaging 200 MB. Raw input is **20 TB/day**, about 231 MB/s on average. At 3× for original plus renditions, allow 60 TB/day before replicas and lifecycle policies.
- At 250,000 simultaneous viewers averaging 3 Mb/s, edge delivery is **750 Gb/s**. A 95% byte hit ratio still implies 37.5 Gb/s of origin traffic. One four-second segment per viewer implies 62,500 segment requests/s at the edge, excluding retries and manifests.

## 2. High-level design (HLD)

```mermaid
flowchart TD
  U[Creator] -->|Create upload| A[Video API]
  U -->|Signed parts| O[Object storage]
  A -->|Video and outbox| D[(Metadata DB)]
  D -->|Relay| Q[Encoding queue]
  Q --> W[Transcode workers]
  W -->|Read source and write renditions| O
  W -->|Verified completion| A
  P[Player] -->|Request playback grant| A
  P -->|Fetch media| C[CDN]
  C -->|Cache miss| O
```

1. The API authenticates the creator and reserves an upload ID. Parts go directly to a private bucket using scoped credentials. The API checks the assembled object, length and checksum before accepting completion.
2. One database transaction records the new generation and an outbox event. A relay publishes work and can resend after a crash. Workers write immutable segment paths and rendition playlists, then report verified completion.
3. A publisher writes a master manifest for that generation and atomically switches the published pointer if the generation is still current. Existing readers can finish against the previous version.
4. Playback checks visibility and issues a short-lived grant. The CDN validates access before serving immutable media. Refreshing a grant rechecks visibility. Restrict direct origin access.

## 3. Low-level design (LLD)

| Contract | Important fields | Result |
| --- | --- | --- |
| `POST /videos` | owner from session, request key, expected bytes | 201 with video ID and multipart session. Replay returns the same session. |
| `POST /videos/{id}/complete` | upload ID, part receipts, checksum | 202 with generation. Reject mismatched ownership or checksum. |
| `GET /videos/{id}/playback` | viewer session | 200 with grant and manifest URL, 202 while processing, 404 if unavailable to caller. |

| Stored record | Key | Fields and rule |
| --- | --- | --- |
| Video | video ID | owner, desired generation, published generation, visibility |
| Rendition | video ID + generation + quality | path, digest, verified time. A repeated quality occupies one row. |
| Outbox | event ID | generation, event kind, delivered time. Index undelivered events. |

**Responsibilities** — `UploadService.finish` binds a source version to a generation. `Encoder.run` writes one quality. `Publisher.complete` validates the generation and checks required profiles using a row lock. `PlaybackService.grant` reads only the published pointer.

```mermaid
sequenceDiagram
  participant W as Worker
  participant P as Publisher
  participant D as Metadata
  participant S as Storage
  W->>P: Complete generation 2, 720p
  P->>D: Record unique verified profile
  D-->>P: 360p and 720p are present
  P->>S: Put immutable generation 2 manifest
  P->>D: Publish only if desired generation is 2
  D-->>P: Updated or superseded
```

The final database step also rechecks eligibility. A crash between storage and database leaves an unreferenced manifest. A reconciler finishes eligible generations and later removes abandoned objects after a grace period.

## 4. Failure drill and trade-offs

Suppose a creator replaces generation 1 while its last encoder is running. Counting any two completion messages can publish a mixture of generations. Counting unique profiles for the **current generation** prevents both that race and early publication from retries.

| Condition | Response | Watch |
| --- | --- | --- |
| Broken input retries forever | Bound retries, quarantine the source, show the creator an error | Oldest pending work and failures by codec |
| A viral clip misses at many edges | Collapse identical origin fetches and add an origin shield | Origin bytes, first-frame p95, rebuffer ratio |
| A creator withdraws a clip | Stop new grants, purge edges and revoke at the edge if immediate removal is required | Time to deny playback |

Waiting for both renditions increases publishing delay. If creator wait time dominates, publish a complete low-resolution-only manifest first, then publish a new immutable manifest with HD. Never advertise a missing rendition.

## 5. Run the counterexample

From the repository root run `python3 -m examples.streaming`. The [SQLite model](../examples/streaming.py) handles completion state only. It assumes outputs are verified and omits the object store, manifest writer and network.

| Input | Expected state |
| --- | --- |
| Generation 1, 720p | STALE |
| Generation 2, 360p twice | PROCESSING after both calls |
| Generation 2, 720p | READY |

**Interview follow-up** — When would adding encoding workers make first-frame latency worse? If workers and cache misses contend for the same storage bandwidth, the long-running jobs can starve playback. Isolate capacity and throttle encoding against origin latency.

[Compare playlist writes in Spotify](spotify.md)
