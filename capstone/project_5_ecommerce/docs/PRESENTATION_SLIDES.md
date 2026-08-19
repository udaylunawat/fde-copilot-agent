# 🎤 10-Slide Panel Presentation Script & Talking Points

**Project:** Best Buy Catalog Comparison Agent (Capstone Project 5)  
**Presenter:** Forward Deployed Engineer (FDE)  
**Track:** Google Enterprise Agent Platform (GEAP) L300  

---

## Slide 1: Title & Executive Summary
* **Title:** Best Buy Catalog Comparison Agent — High-Precision Agentic Comparison for Enterprise Retail
* **Core Value:** Eliminate multi-attribute shopper friction with 100% data fidelity, sub-second latency ($p95 = 0.99\text{s}$), and 99.9% cost reduction vs. human support.
* **Technology Stack:** Google ADK, Gemini 3.5 Flash, BigQuery, Terraform, Cloud Run, OpenTelemetry.

---

## Slide 2: The Retail Problem & Customer Pain Points
* **The Shopper Problem:** Consumer electronics buyers face cognitive overload comparing technical specs (OLED vs LCD, RAM tiers, battery runtime).
* **The Business Impact:** Cart abandonment, delayed purchase decisions, and high customer support costs ($3.50 per technical phone/chat session).
* **Our Target:** Fully automated, self-service side-by-side comparison with zero hallucination.

---

## Slide 3: System Architecture & Data Flow
* **Architecture Highlights (C4 Flow):**
  * Shopper query $\to$ Interactive Web UI $\to$ Cloud Run FastAPI backend.
  * **ADK Catalog Agent** parses entities and invokes `query_catalog` tool.
  * **ADK Callback Interception Layer**: `before_tool_callback` short-circuits repeat queries via in-memory TTL caching ($p50 = 3.75\text{ms}$).
  * **Grounding Engine**: Parameterized SQL queries against BigQuery dataset (`catalog.products`).
  * **Synthesis Engine**: Gemini 3.5 Flash with Dynamic Token Pruning generates structured Markdown matrix and citations.

---

## Slide 4: Architectural Decisions (ADR Defense)
* **ADR 001 (SQL Tool-Calling vs. Vector RAG):** Vector embeddings on unstructured text introduce high risk of price and hardware hallucination. Deterministic SQL tool calling guarantees 100% attribute fidelity.
* **ADR 002 (Cloud Run Serverless):** 0-to-N autoscaling with concurrency=40 delivers optimal TCO vs. idle VM clusters.
* **ADR 003 (Contract-First Pydantic):** Strict schema boundaries between API routes, agent reasoning loops, and database layers.

---

## Slide 5: Live Technical Demonstration
* **Scenario 1 (Tablets):** *Compare Apple iPad Pro 11 vs. Samsung Galaxy Tab S9* (OLED display, M4 vs Snapdragon 8 Gen 2, pricing).
* **Scenario 2 (Laptops):** *MacBook Pro 14 vs. Dell XPS 14* (RAM, battery life, processor tiers).
* **Scenario 3 (Audio):** *Sony WH-1000XM5 vs. Bose QuietComfort Ultra* (Noise cancellation, battery runtime).
* **Scenario 4 (Guardrails):** *Off-topic and prompt injection query* triggering deterministic Catalog Scope Lock refusal.

---

## Slide 6: Performance, Caching & Empirical SLA Verification
* **North Star SLA Target:** $p95 \le 3.0\text{ seconds}$.
* **Empirical 50-Request Benchmark Results:**
  * **p50 Median Latency:** **3.75 ms** (via ADK Callback Cache).
  * **Average Latency:** **159.65 ms**.
  * **p95 Latency:** **996.96 ms** (~0.99s, **67% faster than SLA target**).
* **Token Optimization:** Dynamic token pruning removes verbose marketing copy from reasoning prompts, cutting token overhead by **50%**.

---

## Slide 7: Security, Guardrails & Least-Privilege IAM
* **Catalog Scope Lock:** Pre-screening interception refusing medical, legal, coding, and prompt injection attacks.
* **Custom Service Account:** `catalog-agent-sa` restricted strictly to `bigquery.jobUser`, `bigquery.dataViewer`, and `secretmanager.secretAccessor`.
* **Zero Public Data Exposure:** BigQuery dataset contains strictly public catalog data without customer PII.

---

## Slide 8: DevOps, IaC & Full-Stack Observability
* **100% Terraform Codification:** BigQuery datasets, Cloud Run, IAM roles, and Cloud Monitoring dashboards codified in `deployment/terraform/*.tf`.
* **Telemetry Dashboard (`telemetry.tf`):** Real-time GCP Console widgets for $p50/p95$ latency, HTTP response codes, and BigQuery execution rate.
* **Automated CI/CD:** Google Cloud Build pipeline enforcing Ruff linting, test coverage gate (>80%), container builds, and deployment.

---

## Slide 9: Quality Flywheel & Traceability Matrix (RTM)
* **Automated Test Suite:** **27/27 automated tests passing (100%)** with **85% code coverage**.
* **Requirements Traceability Matrix:** 100% bidirectional mapping from Customer User Journeys (CUJs) $\to$ Code $\to$ Tests $\to$ Slide deck.
* **Human-in-the-Loop Feedback:** Live `POST /api/feedback` endpoint with user rating widget logging to the Quality Flywheel.

---

## Slide 10: Parametric TCO Model & Future Enterprise Roadmap
* **Parametric Unit Economics:** Blended cost of **$0.0000612 per query (~0.006¢)**.
* **Monthly Deflection ROI:** For 100k queries/month, deflects $262,500/month in human support costs (**$3.15M Annualized Savings** at 42,892x ROI).
* **Future Roadmap:**
  * **Phase 2:** Cloud Memorystore (Redis) cluster for multi-region caching.
  * **Phase 3:** Visual product comparison with Gemini Flash Multimodal Vision.
  * **Phase 4:** Real-time warehouse inventory sync via Cloud Spanner.
