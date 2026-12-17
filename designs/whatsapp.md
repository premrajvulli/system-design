[All designs](../README.md) / Messaging

# WhatsApp • Delivering a message after reconnect

**Decision** — Persist a message before acknowledging it. Deduplicate sends by client-generated ID, order messages per conversation and keep a separate delivery cursor per device.

Hypothetical design. Assume one-to-one conversations, multiple devices and opaque encrypted payloads. Key management, group chat and calls are separate design interviews.

## 1. Scope and sizing

A sender should see an accepted message after reconnecting. A disconnected recipient should catch up without gaps. Target p95 online delivery under one second in a region. Assume 5 million users × 40 messages/day = 200 million messages/day, about 2,315 writes/s average or 23,150/s at 10× peak. At 1 KB/message that is 200 GB/day before indexes, device envelopes and replicas. With two recipient devices, plan for up to twice the online delivery attempts.

## 2. High-level design (HLD)

```mermaid
flowchart TD
  S[Sender] --> G[Socket gateway]
  G --> M[Conversation service]
  M --> D[(Message log and outbox)]
  D -->|Relay| Q[Delivery queue]
  Q --> W[Dispatcher]
  W --> R[Recipient gateway]
  R --> P[Device]
  P -->|Catch up by cursor| M
```

Partition the authoritative log by conversation. The service authenticates the sender and checks membership. A single transaction allocates a sequence, stores the message and writes the dispatch event. A dispatcher finds currently connected devices. An offline notification is a hint to fetch from the durable log. A queue outage delays push while pulls remain possible.

## 3. Low-level design (LLD)

| Operation | Rule |
| --- | --- |
| `POST /threads/{id}/messages` | Supply client ID and encrypted envelope. Return original sequence on a matching retry. Reject changed content under the same ID. |
| `GET /threads/{id}/messages?after=81&limit=50` | Check membership. Read the next ordered page using the sequence index. |
| `PUT /threads/{id}/devices/{id}/cursor` | Authenticate the device. Acknowledge a contiguous prefix of locally persisted messages. |

- `threads(id, last_seq)` serializes sequence allocation. Use a transactional counter per conversation. A failed insert must roll back its increment.
- `messages(thread, seq, sender, client_id, body_digest, envelope)` has primary key `(thread, seq)` and unique key `(thread, sender, client_id)`.
- `cursors(thread, device, through_seq)` stores a monotonic delivery position. Read receipts use separate state. A server acceptance does not imply delivery or reading.

```mermaid
sequenceDiagram
  participant D as Device
  participant G as Gateway
  participant L as Log
  G->>D: Sequence 83 arrives before 82
  D->>L: Fetch after 81
  L-->>D: 82 and 83
  D->>D: Store each once and advance prefix
  D->>G: Acknowledge through 83
```

**Implementation rule** — `Inbox.store` writes each received message under a unique sequence key. `Cursor.advance` loops while the next sequential row exists. Persist the new cursor in the same transaction as the messages. An out-of-order delivery may be buffered but cannot advance the cursor over a hole.

## 4. Failure test and trade-offs

| Received | Saved sequences after 81 | Cursor |
| --- | --- | --- |
| 83 | 83 | 81 |
| 83 again | 83 | 81 |
| 82 | 82, 83 | 83 |
| 85 | 82, 83, 85 | 83 |

Measure oldest undelivered age, duplicate suppression, socket reconnects and the gap between last stored and acknowledged sequence. Keep a tombstone for deleted messages while they can block active cursors. A cursor older than retained history needs explicit resynchronization.

**Interview follow-up** — Why avoid a global order? Independent conversations have no shared order requirement. A global sequencer adds cross-region coordination without improving what either participant sees. A busy group would challenge per-thread serialization and deserves its own fan-out design.
