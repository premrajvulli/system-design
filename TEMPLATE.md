# [Product] • [One question the design answers]

**Decision** — State the user-visible guarantee, the mechanism that protects it and the cost.

## 1. Requirements and estimates

Describe two user actions, one exclusion, a latency or reliability target and the strongest consistency requirement. Label assumptions. Show the arithmetic for throughput, peak load, storage or bandwidth.

## 2. High-level design (HLD)

Replace the nodes below. Label the read and write paths and identify the source of truth.

```mermaid
flowchart TD
  C[Client] -->|Submit| A[API]
  A -->|Commit| D[(Database)]
  D -->|Relay| W[Worker]
```

Explain a successful request, retry boundaries, partitioning and behavior during dependency failure.

## 3. Low-level design (LLD)

Specify the API request, response, errors, identity, keys, indexes, object responsibilities, transaction boundary and one invariant. Show the hardest interaction with a sequence or state diagram. Include concrete example values.

## 4. Failure experiment

| Step | Input or fault | Expected state | Observed result if tested |
| --- | --- | --- | --- |
| 1 | Initial write | | |
| 2 | Failure | | |
| 3 | Retry or recovery | | |

## 5. Trade-offs and interview follow-up

Name one alternative. Under what measured condition would you change the design? Explain how to detect failure, roll back and confirm recovery. Link runnable evidence or explicitly label the exercise as design only.
