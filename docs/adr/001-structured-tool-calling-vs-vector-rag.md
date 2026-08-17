# ADR 001: Structured SQL Tool-Calling vs. Unstructured Vector RAG

## Status
**Accepted** (2026-08-17)

## Context
When building a product comparison assistant for consumer electronics, customers require 100% accurate, up-to-date prices, numerical hardware specifications (RAM, SSD, screen resolution), and exact model attributes.
Traditional unstructured Vector RAG approaches (chunking product text and searching embeddings) present notable risks:
1. Embedding similarity search often mixes up model generations (e.g. iPad Pro M2 vs M4).
2. Numerical specifications and pricing fluctuate rapidly and can be hallucinated by generative models.
3. Updating an embedding index requires significant re-indexing compute and introduces indexing lag.

## Decision
We implemented **Structured SQL Tool-Calling** via Google ADK against Google BigQuery (`catalog.products`) using parameterized queries with strict Pydantic inputs.

## Consequences
### Positive:
- **100% Spec & Price Fidelity:** The generative model is physically barred from recalling specs from weights; it only formats verified SQL row returns.
- **Zero Hallucination:** Eliminates pricing errors and outdated discount claims.
- **Real-Time Data Availability:** Any price change or inventory update committed to BigQuery is immediately reflected on the next query without vector re-indexing.
- **Deterministic Evaluation:** Pytest suites can assert exact string/numerical matches between BigQuery records and output tables.

### Negative / Trade-offs:
- Requires catalog data to be normalized in BigQuery tables rather than unstructured PDF/text blobs.
