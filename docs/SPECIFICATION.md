# 📑 Functional & Technical Specification: Best Buy Catalog Comparison Agent

**Document Version:** 2.0.0  
**Project Track:** Google Enterprise Agent Platform (GEAP) L300  
**Target Platform:** Google Cloud Platform (Cloud Run, BigQuery, Vertex AI, Cloud Trace)  
**Status:** Approved & Implemented  

---

## 1. Executive Summary & Business Problem

TechBuy Retailers (operating a major consumer electronics eCommerce marketplace) requires an autonomous, natural-language **Product Comparison Agent** to assist shoppers in comparing complex hardware specifications, features, and pricing across consumer electronics categories (Tablets, Laptops, Audio, Smartphones, 4K OLED TVs).

Shoppers frequently struggle to evaluate trade-offs between competing electronic devices across multi-page product detail pages. Traditional keyword search engines return ungrounded links, while generative LLMs hallucinate inaccurate specifications and outdated prices.

### 🎯 Core Objectives:
1. **Zero Specification & Pricing Hallucination**: Retrieve 100% accurate, live product attributes directly from Google BigQuery via deterministic tool calling.
2. **Side-by-Side Synthesis**: Generate structured Markdown comparison matrices with inline SKU citations and executive summary narratives.
3. **Sub-Second Latency SLA**: Achieve $p95 \le 3.0\text{s}$ (production SLA) and $p50 < 50\text{ms}$ (cached).
4. **Autonomous Interoperability (A2A)**: Expose standards-compliant Agent-to-Agent discovery endpoints for Gemini Enterprise.
5. **100% Automated DevSecOps**: Fully codified Terraform infrastructure and one-command Cloud Run automated deployment pipelines.

---

## 2. Personas & User Journeys

```mermaid
journey
    title Shopper & Enterprise User Journey
    section Product Discovery
      Enters natural language query: 5: Shopper
      Pre-execution scope validation: 5: System
    section Tool Execution & Grounding
      Extracts target product entities: 5: Agent
      Queries BigQuery catalog table: 5: BigQuery Tool
      Returns structured hardware specs: 5: Database
    section Synthesis & Response
      Prunes marketing tokens: 5: FinOps Engine
      Synthesizes Markdown comparison matrix: 5: Gemini 2.5/Flash
      Attaches verified SKU citations: 5: Agent
    section Feedback & Interoperability
      Interacts with comparison table: 5: Shopper
      Submits rating / feedback: 5: Shopper, Feedback API
      A2A discovery by fleet: 5: Gemini Enterprise
```

### Key Personas:
* **The Consumer Electronics Shopper**: Inputs natural language queries (e.g., *"Compare the M4 iPad Pro 11-inch with the Galaxy Tab S9"*), expecting instant side-by-side matrices without wading through dense spec sheets.
* **The Enterprise Multi-Agent Fleet (A2A)**: Invokes the Catalog Comparison Agent as a specialized tool via standard Agent-to-Agent protocols (`/.well-known/agent-card.json`).
* **The Forward Deployed Engineer / DevOps**: Operates, audits, and deploys the system via codified CI/CD and Terraform without manual console clicks.

---

## 3. Functional Requirements (FR)

| ID | Functional Requirement | Description | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| **FR-1** | **Natural Language Entity Extraction** | Agent parses product names, models, and requested comparison dimensions from free-form text. | Correctly identifies $\ge 2$ target products and attributes from user query. |
| **FR-2** | **Deterministic Tool Calling** | Agent calls `query_catalog` against BigQuery with parameterized SQL queries. | No raw LLM spec recall; 100% of product data sourced from BigQuery. |
| **FR-3** | **Dynamic Attribute Extraction** | System parses variable hardware attributes (CPU, RAM, display, battery, OS) from the dynamic `specifications` JSON column. | Supports heterogeneous hardware schemas across categories. |
| **FR-4** | **Structured Markdown Comparison Matrix** | Formats comparison output as a clean, standardized Markdown table with feature rows and product columns. | Table contains columns for each product, rows for price and key specs, and value-for-money analysis. |
| **FR-5** | **Verified SKU Citations** | Every compared product includes an inline citation containing its official SKU ID and exact BigQuery price. | Output contains `[SKU: <ID>] <Name> - $<Price>`. |
| **FR-6** | **Pre-Execution Scope Lock** | Refuses out-of-domain requests (medical advice, code injection, political, non-retail) before invoking LLM or SQL tools. | Rejects out-of-scope prompts with deterministic refusal message in $< 10\text{ms}$. |
| **FR-7** | **Human-in-the-Loop Feedback API** | Exposes `POST /api/feedback` endpoint to capture user ratings (1-5), comments, and session IDs. | Feedback persisted in memory and streamed to BigQuery telemetry. |
| **FR-8** | **A2A Agent Card Standard** | Publishes `GET /.well-known/agent-card.json` conforming to Google ADK and Gemini Enterprise standards. | Returns valid JSON schema defining agent capabilities, inputs, outputs, and auth requirements. |
| **FR-9** | **Versus Multi-Attribute Matchup Engine** | Computes 0–100 index scores, comparative radar charts, and category winner badges. | Provides rich side-by-side hero cards, category breakdown, and The Ruling verdict. |
| **FR-10** | **BigQuery Telemetry Persistence** | Persists execution events, latencies, cache hit flags, and feedback to `catalog.telemetry_logs`. | Partitioned daily table tracking user queries and quality metrics in BigQuery. |
| **FR-11** | **GEAP Agent Registry Integration** | Integrates with `agents-cli` for Agent Platform CLI evaluations and Gemini Enterprise registration. | Publishes to Google Agent Registry via `publish_gemini_enterprise.sh`. |

---

## 4. Non-Functional Requirements & SLAs (NFR)

| ID | Dimension | Requirement & Target Metric | Production Verification Method |
| :--- | :--- | :--- | :--- |
| **NFR-1** | **Data Accuracy** | **$100.0\%$ Agreement**: Spec values in generated matrices must match BigQuery values with $0.00\%$ deviation. | Automated Heuristic Accuracy Test Gate (`test_eval_accuracy.py`). |
| **NFR-2** | **Query Latency** | **$p95 \le 3.0\text{s}$** (uncached target) / **Measured: $0.98\text{s}$**.<br>**$p50 \le 50\text{ms}$** (cached target) / **Measured: $3.75\text{ms}$**. | Automated Latency SLA Test Gate (`test_latency_sla.py`). |
| **NFR-3** | **Test Code Coverage** | **$\ge 80.0\%$ Unit & Integration Test Coverage** across `backend/src/`. | `pytest --cov=backend/src --cov-fail-under=80` enforced in CI/CD. |
| **NFR-4** | **FinOps Efficiency** | **$\ge 40\%$ Input Token Reduction** via Dynamic Token Pruning during table generation. | Automated Token Pruning Benchmark (`test_token_pruning.py`). |
| **NFR-5** | **Zero-Trust Security** | Machine-to-Machine (M2M) IAM invoker authentication + Identity-Aware Proxy (IAP) support. | `verify_security.sh` / Cloud Run IAM policy checks. |
| **NFR-6** | **Resilience & Fault Tolerance** | Exponential backoff retries with jitter on GCP API HTTP 429/500/503; offline mock data fallback. | Fault-injection unit tests (`test_agent_tools.py`). |
| **NFR-7** | **Observability** | OpenTelemetry request tracing with Google Cloud Trace integration. | OpenTelemetry trace verification (`test_observability.py`). |

---

## 5. Scope Boundaries

### ✅ In-Scope:
* **Dual Ingestion Modes Supported in BigQuery (`catalog.products`)**:
  * 🔹 **Mode 1 (`sample`, Default)**: Curated static catalog of **20 flagship consumer electronics products** spanning 8 categories (Smartphones, Tablets, Laptops, 4K TVs, Audio, Gaming Consoles, Smartwatches, Monitors).
  * 🔹 **Mode 2 (`full` / `12920`)**: Scaled multi-source catalog of **12,920+ consumer electronics items** combining curated flagships, GSMArena mobile datasets (11,931 devices), and comprehensive laptop databases (972 laptops).
* FastAPI asynchronous backend service containerized via Docker on Google Cloud Run.
* Interactive responsive Web UI with live comparison rendering and feedback widgets.
* Dual-layer continuous evaluation suite (Heuristic Spec Accuracy Gate + Live LLM-as-a-Judge).
* Infrastructure as Code (Terraform) and fully automated bootstrap/deployment scripts (`bootstrap_gcp.sh`, `deploy.sh`, `teardown_gcp.sh`).

### ❌ Explicitly Out-of-Scope:
* Real-time inventory synchronization with live warehouse ERP systems.
* Processing of payment card transactions or shopping cart checkout.
* Multi-region cross-continent data replication.

---

## 6. API Contracts & Interfaces

### 6.1 `POST /api/compare` — Product Comparison Endpoint

**Request Body:**
```json
{
  "query": "Compare Apple iPad Pro 11-inch M4 vs Samsung Galaxy Tab S9"
}
```

**Response Body (`200 OK`):**
```json
{
  "query": "Compare Apple iPad Pro 11-inch M4 vs Samsung Galaxy Tab S9",
  "comparison_matrix": "| Feature | Apple iPad Pro 11 (M4) | Samsung Galaxy Tab S9 |\n| :--- | :--- | :--- |\n| **Price** | $999.00 | $799.99 |\n| **Processor** | Apple M4 | Snapdragon 8 Gen 2 |\n| **Display** | 11.0\" Ultra Retina XDR OLED | 11.0\" Dynamic AMOLED 2X |\n| **Storage** | 256GB | 128GB |\n| **Battery** | 31.29 Wh | 8400 mAh |",
  "summary": "The iPad Pro 11 (M4) offers industry-leading processing power with the M4 chip and Tandem OLED display, while the Galaxy Tab S9 provides exceptional value with bundled S-Pen support and expandable microSD storage at a $200 lower price point.",
  "products_compared": [
    "Apple - 11-Inch iPad Pro (M4) 256GB - Space Black",
    "Samsung - Galaxy Tab S9 - 11\" 128GB - Wi-Fi - Graphite"
  ],
  "citations": [
    "[SKU: TAB-APL-IPRO11-M4] Apple - 11-Inch iPad Pro (M4) 256GB - Space Black - $999.00",
    "[SKU: TAB-SAM-GTS9-128] Samsung - Galaxy Tab S9 - 11\" 128GB - Wi-Fi - Graphite - $799.99"
  ],
  "latency_ms": 980.5,
  "cached": false
}
```

---

### 6.2 `POST /api/feedback` — Human-in-the-Loop Feedback Endpoint

**Request Body:**
```json
{
  "session_id": "sess_89f21a0c",
  "query": "Compare LG C4 OLED vs Samsung S90D OLED",
  "rating": 5,
  "comment": "Accurate pricing and crystal clear spec breakdown."
}
```

**Response Body (`200 OK`):**
```json
{
  "status": "success",
  "message": "Feedback recorded successfully",
  "feedback_id": "fb_e7d23a10"
}
```

---

### 6.3 `GET /.well-known/agent-card.json` — A2A Discovery Card

```json
{
  "name": "bestbuy_catalog_comparison_agent",
  "description": "Autonomous product comparison agent querying BigQuery catalog for consumer electronics.",
  "version": "2.0.0",
  "capabilities": ["product_search", "attribute_comparison", "pricing_analysis"],
  "endpoints": {
    "compare": "/api/compare",
    "feedback": "/api/feedback",
    "health": "/healthz"
  }
}
```

---

## 7. Definition of Done (DoD)

1. **Codebase Quality**: 100% of code formatted with Ruff, zero security warnings from SAST scans, and $>80\%$ test coverage.
2. **Evaluations Passing**: 100% spec accuracy on golden dataset, LLM judge score $\ge 4.5/5.0$, $p95$ latency $\le 3.0\text{s}$.
3. **Deployment**: Container built and deployed to Cloud Run on GCP with green `/healthz` probe.
4. **Documentation**: Scoping, TDD, Expanded Rubric, Architecture, and Runbook fully committed and synchronized in git.
