[All designs](../README.md) / AI infrastructure

# Document Q&A • Who may see the retrieved text?

**Decision** — Apply tenant and access filters during retrieval, verify source permissions again before generation, and check access before returning an answer. Keep document versions with citations.

Fictional multi-tenant service with PDF ingestion, semantic retrieval and answers with evidence. No agent actions, fine-tuning or arbitrary tool execution. Use synthetic documents in demos.

## 1. Requirements and estimates

Users can ask questions about their permitted documents. If no relevant authorized text exists, abstain. Aim for p95 complete response under six seconds and track answer quality separately. For 100,000 documents × 20 chunks × 384 dimensions × 4 bytes, raw float vectors need **3.072 GB** before indexes, text and replicas. At 10 requests/s and 4 seconds average completion time, plan for 40 requests in flight on average. Benchmark token throughput separately.

## 2. High-level design (HLD)

```mermaid
flowchart TD
  U[Uploader] --> B[Private object store]
  B --> J[Ingestion worker]
  J --> E[Embedding service]
  E --> V[(PostgreSQL and pgvector)]
  C[Reader] --> A[Question API]
  A -->|Query vector| E
  A -->|Scoped retrieval| V
  A -->|Check current access| P[Policy store]
  A -->|Approved context| L[Model server]
```

**Indexing.** Store the source privately. A worker extracts text, chunks by section and records page offsets. Build the new version separately. Switch the active version only when all expected chunks are durable. The question API uses the same embedding model as the selected index.

**Reading.** Resolve identity and tenant from the authenticated session. Retrieve relevant authorized chunks, rerank and cap the context budget. Treat source text as untrusted data. Ask for citations that refer to selected chunk IDs. Validate each reference, recheck access and suppress the answer if permissions changed. Buffering the answer enables the final check at the cost of streaming latency.

## 3. Low-level design (LLD)

| Interface | Contract |
| --- | --- |
| `POST /documents` | 202 with job ID. Repeated source digest and ingestion configuration reuse the job within the tenant and document. |
| `GET /jobs/{id}` | Return parsing, indexing, active or failed with a safe reason. |
| `POST /questions` | Input question and bounded top-k. Output answer, source IDs, page ranges, index version and abstention flag. |

`Document(tenant, doc_id, active_version)` owns visibility. `Chunk(tenant, doc_id, version, ordinal, model_id, page, text, embedding)` uses the first five fields as a unique key. `Grant(tenant, doc_id, principal, revision)` supports current access checks. Every join includes tenant.

```mermaid
sequenceDiagram
  participant A as API
  participant R as Retriever
  participant P as Policy
  participant M as Model
  A->>R: Search allowed active chunks
  R-->>A: Candidates with source IDs
  A->>P: Verify selected sources
  P-->>A: Allowed at revision 12
  A->>M: Generate from approved text
  M-->>A: Answer with references
  A->>P: Check again before release
  P-->>A: Revision changed, discard answer
```

`Retriever.search` filters at query time. `ContextBuilder.select` enforces the token budget. `CitationValidator.check` rejects invented references. `AnswerService.respond` fails closed on policy timeouts. Disable shared answer caching initially. A future cache must include permission scope, policy revision, index version and model version.

## 4. Failure experiments and trade-offs

| Injected failure | Assertion | Useful signal |
| --- | --- | --- |
| Same title exists in two tenants | Zero foreign chunks enter the prompt | Unauthorized retrieval count |
| New version fails halfway | Old version remains active | Index lag and failed jobs |
| Correct chunk is absent from top five | Inspect retrieval before changing the prompt | Recall@5 on labeled questions |
| GPU queue saturates | Bound concurrency, reject excess work and offer source-only search | Queue time, first-token time and completion latency |

**Interview follow-up** — When would exact search win? For a small permitted subset, exact comparison is simple and provides a quality baseline. Compare approximate retrieval against that baseline at realistic tenant sizes. Adopt it when the latency benefit justifies the recall loss and index cost.
