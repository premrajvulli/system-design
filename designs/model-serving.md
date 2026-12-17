[Design index](../README.md) / ML model serving

# ML model serving

**How do you roll back a model without rolling back the application?**

Serve risk predictions from a versioned artifact and roll out a challenger with real-time health checks. Labels arrive a day later. Retraining is excluded.

## Requirements and load

**Target** — Aim for 99.9% availability and p95 under 120 ms. Every response identifies model and feature schema.

**Assumed load** — At 800 requests/s and 40 ms mean service time expect 32 concurrent requests on average. If load tests support eight per replica at the target latency, four is a lower bound. Start testing with six.

## High-level design

```mermaid
flowchart TD
  N0["Caller"] --> N1["API"] --> N2["Version router"]
  N2 --> N3["Stable pool"]
  N2 --> N4["Canary pool"]
  N5["Registry"] --> N6["Loader"] --> N4
  N3 --> N7["Prediction log"]
  N4 --> N7
```

Verify the approved artifact digest and schema in a staging pool. Warm with representative requests before readiness. Assign canary traffic by stable entity hash. Join delayed labels by prediction ID and compare slices with sufficient samples.

### Interface and state

- `POST /predict` — Validate feature schema and request size. Return score, decision, request identifier and model version. A malformed input fails before inference.
- **Storage** — A release binds model digest, transform version, threshold and schema. Prediction records hold the minimum fields needed to join later outcomes.

## Where the design can fail

Keep the old pool warm until rollback risk falls. A fast but incorrect model can pass latency checks. Separate immediate availability gates from delayed quality checks and include a conservative policy fallback.

**Failure drill** — The new model returns valid scores but flags almost every record in one region. Compare feature missingness, version mix and the old model on a shadow sample. Route back to the approved release and preserve evidence.

**Signals to watch** — Latency, invalid input rate, score quantiles, drift, and delayed precision and recall by slice.

## Interview follow-up

**Does data drift justify automatic rollback?**

Only after showing that the older release is safer or a defined release policy was violated. A shifted population may affect both models.

[Back to all 25 designs](../README.md)
