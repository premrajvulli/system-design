# System design • From architecture to failure cases

25 interview designs. Each case fits in one Markdown file with a high-level design (HLD), traffic assumptions, a diagram, interface and storage decisions, and a failure to reason through. Product names describe the problem. These are independent proposals with fictional workloads, not descriptions of company internals.

**Start with [YouTube](designs/youtube.md)** for distributed processing or **[Spotify](designs/spotify.md)** for transaction design. Both include a runnable SQLite experiment.

| Case | HLD decision | LLD question |
| --- | --- | --- |
| [YouTube](designs/youtube.md) | Separate transcoding from playback | Can a late encoder publish the wrong version? |
| [Spotify](designs/spotify.md) | Keep playlist writes independent of audio | What if a successful edit loses its response? |
| [WhatsApp](designs/whatsapp.md) | Store before pushing to devices | How can a cursor skip an undelivered message? |
| [Ticket booking](designs/ticket-booking.md) | Keep seat ownership in one database | Who owns a seat when payment succeeds late? |
| [Document Q&A](designs/rag.md) | Separate indexing, retrieval and generation | What if a user loses access during inference? |

## Services and data

| Case | Question |
| --- | --- |
| [Distributed rate limiter](designs/rate-limiter.md) | How strict is a global limit when regions lose contact? |
| [URL shortener](designs/url-shortener.md) | Can a revoked link survive in a cache? |
| [Shared calendar](designs/calendar.md) | Can two teams reserve the same room during a recurring meeting? |
| [Notification delivery](designs/notifications.md) | Can retries respect an opt-out that happened after enqueue? |
| [Instagram-style feed](designs/news-feed.md) | How does a celebrity publish without flooding the queue? |
| [Ride dispatch](designs/ride-dispatch.md) | What stops two riders from winning the same driver? |
| [E-commerce checkout](designs/checkout.md) | What happens when stock expires after a card authorization? |
| [Payment ledger](designs/payments.md) | How do you retry a transfer without moving money twice? |
| [Dropbox-style file sync](designs/file-sync.md) | What happens when two offline devices edit the same file? |
| [Search autocomplete](designs/search.md) | How do you serve fresh suggestions without rebuilding on every keystroke? |

## Platform engineering, ML and cloud security

| Case | Question |
| --- | --- |
| [Distributed job scheduler](designs/job-scheduler.md) | Can a slow worker still write after its lease expires? |
| [Event streaming platform](designs/event-stream.md) | Can you replay a partition without duplicating downstream results? |
| [Centralized logs and metrics](designs/observability.md) | How will monitoring survive a 20× error spike? |
| [CI/CD platform](designs/ci-cd.md) | Can an older pipeline accidentally replace a healthy release? |
| [Multi-team Kubernetes platform](designs/kubernetes-platform.md) | What keeps a bad rollout from exhausting a shared cluster? |
| [ML feature store](designs/feature-store.md) | Will training data accidentally contain the future? |
| [ML model serving](designs/model-serving.md) | How do you roll back a model without rolling back the application? |
| [LLM inference gateway](designs/llm-gateway.md) | How do you stop a few long prompts from blocking everyone? |
| [Incident response and recovery](designs/incident-response.md) | Can a duplicate alert trigger two recoveries? |
| [Cloud security event pipeline](designs/cloud-audit.md) | How do you detect a missing audit stream? |

[Interview sources and practice format](SOURCES.md)

## Reproduce two failure cases

Run from the repository root with Python 3.10+ and SQLite support. No external packages or services required.

```bash
python3 -m examples.streaming
python3 -m unittest discover -v
```

[Implementation](examples/streaming.py) · [Regression tests](examples/test_streaming.py) · [Case study template](TEMPLATE.md)

The first demo receives four encoder reports but only two count. The second processes two identical requests but stores one playlist entry. The executable scope is intentionally small. The architecture diagrams describe the larger systems the examples model.

## How to challenge a design

Start with the outcome that must remain true. Change one assumption, such as a disconnected device, a hot playlist or a failed database transaction. Follow the write through the diagram and test the smallest rule that protects the outcome. Record the cost and the condition that would justify a different design.

Use one file under `designs/` for each new system. Add a row above when the case has a concrete failure trace. Separate measured results from estimates.
