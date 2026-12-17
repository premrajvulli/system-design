[Design index](../README.md) / Multi-team Kubernetes platform

# Multi-team Kubernetes platform

**What keeps a bad rollout from exhausting a shared cluster?**

Offer a self-service deployment path with tenant boundaries, workload identity, quotas and observability. Host trusted internal teams. Strongly hostile tenants require stronger isolation.

## Requirements and load

**Target** — Target 99.9% API availability. Preserve room for one node failure and rolling upgrades.

**Assumed load** — 60 services × 3 replicas × 0.5 requested CPU = 90 CPU cores. With 8 allocatable cores/node, 12 nodes barely fit. Fifteen provide 120 cores, leaving 22 spare after one failure, before surge and placement effects.

## High-level design

```mermaid
flowchart TD
  N0["Engineer"] --> N1["Git review"] --> N2["GitOps controller"] --> N3["Admission policy"]
  N3 --> N4["Workloads"]
  N5["Gateway"] --> N6["Service"] --> N4
  N4 --> N7["Metrics"] --> N8["Autoscaler"]
  N8 --> N4
```

Validate manifests in CI and admission. A controller reconciles the exact digest. Readiness gates traffic. Spread replicas across failure domains and define budgets for voluntary evictions. Use service accounts with only needed access.

### Interface and state

- `POST /service-requests` — A team submits owner, resource requests, limits, image digest and exposure class. The platform opens a reviewed configuration change and returns a tracking ID.
- **Storage** — Git records desired state. Kubernetes stores observed resources and conditions. Namespace-scoped identities, quotas and default-deny policies apply per team.

## Where the design can fail

Quotas stop a single tenant requesting everything. They do not create capacity. Check node shape, placement constraints, surge and unavailable zones before an upgrade. Verify the network plugin enforces policies.

**Failure drill** — Deploy a revision with a wrong readiness path while one node is unavailable. Measure whether old replicas keep serving. Stop a stalled rollout and revert the desired Git revision. A manual fix alone may be undone by reconciliation.

**Signals to watch** — Pending pods by reason, throttling, rollout progress, ready endpoints and p95 latency.

## Interview follow-up

**When should a tenant get a dedicated cluster?**

Separate control planes reduce blast radius for conflicting compliance, trust or upgrade requirements. They also increase baseline spend and fleet maintenance.

[Back to all 25 designs](../README.md)
