# ADR 002: Serverless Cloud Run vs. GKE for Agent Hosting

## Status
**Accepted** (2026-08-17)

## Context
The agent application must run inside an Argolis development sandbox, scale dynamically during high-traffic shopping periods (e.g. Black Friday comparisons), and minimize idle infrastructure costs.

## Decision
Deploy the containerized FastAPI and ADK Agent backend to **Google Cloud Run (v2)**.

## Consequences
### Positive:
- **Zero Idle Cost:** Scales to 0 instances when idle, perfectly aligning with sandbox economics.
- **Sub-Second Scaling:** Rapidly autoscales from 0 to 10 instances on concurrent traffic surges.
- **Built-in Security:** Automatic HTTPS endpoint termination, integrated Identity-Aware Proxy (IAP) support, and native Secret Manager integration.
- **Fast CI/CD:** Cloud Build can build and deploy the container in under 2 minutes.

### Negative / Trade-offs:
- Ephemeral containers require external state storage (e.g. BigQuery or Cloud SQL) if persistent multi-turn chat sessions are required.
