# System design • From architecture to failure cases

Five interview designs. Each case fits in one Markdown file with a high-level design (HLD), low-level design (LLD), traffic assumptions, diagrams, contracts and a failure to reason through. Product names describe the problem. These are independent proposals with fictional workloads, not descriptions of company internals.

**Start with [YouTube](designs/youtube.md)** for distributed processing or **[Spotify](designs/spotify.md)** for transaction design. Both include a runnable SQLite experiment.

| Case | HLD decision | LLD question |
| --- | --- | --- |
| [YouTube](designs/youtube.md) | Separate transcoding from playback | Can a late encoder publish the wrong version? |
| [Spotify](designs/spotify.md) | Keep playlist writes independent of audio | What if a successful edit loses its response? |
| [WhatsApp](designs/whatsapp.md) | Store before pushing to devices | How can a cursor skip an undelivered message? |
| [Ticket booking](designs/ticket-booking.md) | Keep seat ownership in one database | Who owns a seat when payment succeeds late? |
| [Document Q&A](designs/rag.md) | Separate indexing, retrieval and generation | What if a user loses access during inference? |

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
