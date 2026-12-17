[Design index](../README.md) / Dropbox-style file sync

# Dropbox-style file sync

**What happens when two offline devices edit the same file?**

Upload changed chunks, sync metadata and keep recoverable versions. Deduplicate only inside a tenant. Collaborative text editing is excluded.

## Requirements and load

**Target** — Aim to expose new metadata within five seconds of finalize. Never silently discard either edit.

**Assumed load** — 100,000 uploads/day averaging 40 MiB imply 1 million four-MiB chunks/day before deduplication. If 70% already exist, about 1.14 TiB/day of new data remains.

## High-level design

```mermaid
flowchart TD
  N0["Device"] --> N1["Sync API"] --> N2["Metadata DB"]
  N0 --> N3["Private chunk store"]
  N1 --> N3
  N2 --> N4["Change log"] --> N5["Other devices"]
```

Ask which tenant-scoped chunks are missing. Upload and verify them, then commit an immutable manifest and compare-and-swap the head. Pull the change feed after reconnect and treat notifications as hints.

### Interface and state

- `PUT /files/{id}/versions` — Send a parent version and ordered chunk digests. Return the new version or a conflicting head and a recovery option.
- **Storage** — Manifest contains tenant, file ID, parent version, ordered chunk references and length. Index the per-tenant change stream by monotonically committed sequence.

## Where the design can fail

Use delayed garbage collection. Retain chunks referenced by older manifests and protect in-flight uploads with leases. Recheck references before deletion.

**Failure drill** — Laptop and phone start on v4. Laptop commits v5. Phone uploads a different v5 candidate. Keep the phone manifest as a conflict copy and leave the primary head unchanged until the user merges.

**Signals to watch** — Conflict rate, orphan bytes, change lag and checksum failures.

## Interview follow-up

**Why not deduplicate globally?**

Cross-tenant deduplication can reveal content presence and complicate deletion. Tenant-local storage spends extra bytes for simpler isolation.

[Back to all 25 designs](../README.md)
