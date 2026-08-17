# ADR 003: Contract-First Design with Pydantic Schemas

## Status
**Accepted** (2026-08-17)

## Context
To ensure seamless integration between the UI, FastAPI backend, ADK Agent, and BigQuery data layer, we need strict schema enforcement that prevents runtime serialization bugs and enables automated OpenAPI documentation.

## Decision
Adopt a **contract-first Pydantic model structure** (`backend.src.models.schemas`) for all tool parameters, API payloads, and comparison matrices.

## Consequences
### Positive:
- **Runtime Type Safety:** Automatic validation of incoming JSON payloads and query parameters.
- **Auto-Generated OpenAPI Specs:** Interactive `/docs` Swagger UI available out of the box.
- **Mockability in Pytest:** Clean fixture generation for unit and integration testing.
