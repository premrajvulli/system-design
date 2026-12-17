[Design index](../README.md) / LLM inference gateway

# LLM inference gateway

**How do you stop a few long prompts from blocking everyone?**

Serve several tenants through pooled GPU workers with streamed responses, cancellation and quotas. Assume approved models only. Training and autonomous tools are excluded.

## Requirements and load

**Target** — Target first token under two seconds p95 for the short-prompt class. Reject excessive work before allocating GPU memory.

**Assumed load** — 20 requests/s at 600 input and 150 output tokens demand 12,000 prefill tokens/s and 3,000 generated tokens/s. Estimate them separately and benchmark mixed workloads.

## High-level design

```mermaid
flowchart TD
  N0["Client"] --> N1["Gateway"] --> N2["Budget check"] --> N3["Fair queues"]
  N3 --> N4["Batch scheduler"] --> N5["GPU pool"]
  N5 --> N6["Stream relay"] --> N0
  N2 --> N7["Usage ledger"]
```

Authorize the tenant, tokenize with the selected model and reserve capacity against the ceiling. Place long prompts in a separate scheduling class. Batch compatible requests within a measured memory envelope. Return unused budget after completion.

### Interface and state

- `POST /generations` — Supply an allowed model alias, input and maximum output tokens. Return a stream ID or a throttling response with a retry interval.
- **Storage** — Reserve a token ceiling by tenant and request ID. Persist usage, cancellation status and resolved model digest. Avoid raw prompt logging by default.

## Where the design can fail

Large requests consume cache memory and delay small ones. Cap context and queue depth. Stop generation on disconnect and expire orphaned reservations only after confirming worker state.

**Failure drill** — Disconnect after receiving 30 tokens. Verify the worker cancels, its cache allocation is reclaimed and usage settles once. A new request should not silently resume an unrelated stream or replay chargeable work.

**Signals to watch** — Time to first token, inter-token gap, queue age per class, cache pressure and tokens per unit cost.

## Interview follow-up

**Would you automatically retry a partially delivered stream?**

A second generation can diverge. Return an explicit interruption and offer a new request unless the backend supports verified resume.

[Back to all 25 designs](../README.md)
