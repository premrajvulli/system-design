[Design index](../README.md) / Shared calendar

# Shared calendar

**Can two teams reserve the same room during a recurring meeting?**

Book rooms, invite attendees and edit individual occurrences. Treat attendee conflicts as warnings. Only the room has exclusive occupancy. Exclude cross-company scheduling.

## Requirements and load

**Target** — Reject overlapping confirmed reservations. Aim for a room search in 300 ms p95.

**Assumed load** — 100,000 active calendars with 20 events/week produce 2 million occurrences/week. A 12-week materialized horizon holds about 24 million rows before attendees.

## High-level design

```mermaid
flowchart TD
  N0["Organizer"] --> N1["Scheduling API"] --> N2["Reservation DB"]
  N2 --> N3["Outbox"] --> N4["Invite worker"]
  N1 --> N5["Free busy cache"]
  N4 --> N6["Attendee"]
```

Expand a bounded recurrence using the specified timezone and explicitly resolve ambiguous local times. Check conflicts inside a single transaction and commit the whole requested horizon together. Notifications follow the commit.

### Interface and state

- `POST /rooms/{id}/bookings` — Send timezone, local start, duration, recurrence and request key. Return reserved IDs or 409 with conflicting dates.
- **Storage** — Use half-open UTC intervals and a room-specific exclusion constraint. Keep the timezone, original rule and exception set on the series.

## Where the design can fail

Free/busy search may be stale. Use it for suggestions only. Ask the organizer to choose a new slot if the authoritative write loses. Recompute future occurrences when local rules change.

**Failure drill** — At 09:00 two clients see Room A free. One requests 09:30–10:30, the other 10:00–11:00. Commit exactly one and send one invitation set. A request starting at 10:30 can follow the first.

**Signals to watch** — Reservation conflicts, invitation lag and unexpanded recurrence count.

## Interview follow-up

**What happens after week twelve?**

A background job extends the horizon and reports new conflicts. Show the confirmed-through date instead of promising a room forever.

[Back to all 25 designs](../README.md)
