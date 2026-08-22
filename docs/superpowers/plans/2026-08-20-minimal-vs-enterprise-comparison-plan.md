# 📋 Implementation Plan: Minimal Naïve Baseline vs. Enterprise Rubric Mode & Comparison Report

**Author:** Antigravity  
**Target Environment:** Google Cloud Platform (`bestbuy-catalog-agent`, `us-central1`)  
**Status:** 🟡 Awaiting User Review & Approval (`/plan` mode)  

---

## 1. Goal Description

The user wants to create a **minimal version** of the Best Buy Catalog Comparison Agent that satisfies the core problem statement at the bare minimum level (retrieving and comparing products) **without** following best practices or the expanded rubric (no token pruning, no L1 caching, no Model Armor/scope lock, no multi-agent delegation, no distributed tracing, no A2A card, no HITL feedback flywheel, unauthenticated public ingress).

Additionally:
1. A **CLI flag trigger** in `scripts/deploy.sh` (`./scripts/deploy.sh --mode=minimal` vs `./scripts/deploy.sh --mode=enterprise` or `--minimal` / `--enterprise`) that switches deployment configurations seamlessly.
2. A comprehensive **Comparison Report** (`docs/RUBRIC_BEST_PRACTICES_COMPARISON_REPORT.md`) evaluating the quantitative and qualitative benefits gained by following the standard and expanded rubric across all **12 dimensions**.

---

## 2. Proposed Implementation Components

### Component 1: Minimal Baseline Engine (`backend/src/minimal_main.py`)
- Basic single-file FastAPI server (~70 lines).
- Implements `POST /api/compare` with raw un-indexed SQL lookup and direct unpruned LLM prompting.
- Bypasses Token Pruning, SHA-256 L1 Caching, Model Armor, Multi-Agent Delegation, and OpenTelemetry Tracing.
- Does not expose `/.well-known/agent-card.json` or `/api/feedback`.

### Component 2: Deployment Script Flag Switch (`scripts/deploy.sh`)
- Supports flags: `--mode=minimal` / `--minimal` / `-m minimal` vs `--mode=enterprise` / `--enterprise` (default).
- In `minimal` mode: deploys `backend/src/minimal_main.py`, passes `AGENT_MODE=minimal`, sets `--allow-unauthenticated`, and skips 85% coverage gates.
- In `enterprise` mode: executes full 6-tier QA test ladder (>=85% coverage gate), deploys `backend/src/main.py` with Zero-Trust IAM (`--no-allow-unauthenticated`), Token Pruning, Model Armor, and Canary Rollout.

### Component 3: Test Suite Integration (`tests/test_minimal_mode.py`)
- Validates the minimal mode routes, demonstrates lack of guardrails/caching, and verifies behavior.

### Component 4: Comprehensive Comparison Report (`docs/RUBRIC_BEST_PRACTICES_COMPARISON_REPORT.md`)
- Detailed 12-dimension comparison matrix contrasting Minimal Baseline vs Enterprise Rubric Mode with quantitative latency, token cost, database billed bytes, security jailbreak rates, and CI/CD reliability metrics.
