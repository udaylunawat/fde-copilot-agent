# 🏛️ Best Buy Catalog Comparison Agent — Architecture & System Design

## 1. System Context & Overview

The Best Buy Catalog Comparison Agent provides natural language comparisons across multi-attribute consumer electronics. It bridges the gap between customer queries (e.g., *"Compare iPad Pro 11 M4 vs Galaxy Tab S9"*) and structured enterprise product databases in Google BigQuery.

```mermaid
graph TD
    subgraph ClientLayer [Client & Experience Layer]
        User([Shopper / Retail Agent]) -->|Natural Language Query| UI[React / HTML5 Single Page Web UI]
    end

    subgraph ServiceLayer [Google Cloud Run Application Boundary]
        UI -->|HTTPS / JSON Request| FastAPI[FastAPI REST API Layer]
        FastAPI -->|Extract Intent & Entities| ADK[Google ADK Agent Orchestrator]
        ADK -->|Structured Function Call| Tool[query_catalog Tool Handler]
        Tool -->|Parameterized SQL| BQClient[Google Cloud BigQuery Client]
        ADK -->|Reasoning & Matrix Formatting| LLM[Gemini 2.5 Pro]
    end

    subgraph DataLayer [GCP Data Foundation]
        BQClient -->|Fast SQL Query| BQTable[(BigQuery: catalog.products)]
    end

    subgraph GovernanceLayer [Security & Observability]
        FastAPI -->|Spans & Latency| Trace[Google Cloud Trace]
        FastAPI -->|Structured JSON Logs| Logging[Google Cloud Logging]
        SM[GCP Secret Manager] -->|Runtime Config| FastAPI
        IAM[Least Privilege SA] -.->|Enforce Bounds| BQTable
    end
```

---

## 2. Sequence Diagram (Critical User Journey)

```mermaid
sequenceDiagram
    autonumber
    actor Shopper as Customer / Shopper
    participant UI as Web Frontend
    participant API as FastAPI Backend (Cloud Run)
    participant ADK as ADK Catalog Agent
    participant Tool as query_catalog Tool
    participant BQ as Google BigQuery
    participant LLM as Gemini 2.5 Pro

    Shopper->>UI: Types: "Compare iPad Pro 11 and Galaxy Tab S9"
    UI->>API: POST /api/compare {query, session_id}
    API->>ADK: Route query & apply Catalog Scope Lock
    ADK->>Tool: Call query_catalog(products=['iPad Pro', 'Galaxy Tab S9'])
    Tool->>BQ: Parameterized SQL: SELECT * FROM `catalog.products` WHERE ...
    BQ-->>Tool: Return product rows (SKU, price, specs JSON)
    Tool-->>ADK: Structured payload with verified records
    ADK->>LLM: Synthesize comparison matrix & buying verdict
    LLM-->>ADK: Markdown table + key differences + citations
    ADK-->>API: ChatResponse payload
    API-->>UI: Return JSON with response_markdown & citation badges
    UI-->>Shopper: Render interactive side-by-side comparison
```

---

## 3. Data Contract & Table Schema

### BigQuery Dataset: `catalog` | Table: `products`
* `sku` (STRING, REQUIRED): Unique product identifier (e.g. `TAB-APL-IPRO11-M4`).
* `name` (STRING, REQUIRED): Full commercial name.
* `brand` (STRING, REQUIRED): Manufacturer brand (e.g. `Apple`, `Samsung`, `Dell`).
* `category` (STRING, REQUIRED): Product category.
* `price` (FLOAT64, REQUIRED): Active retail price.
* `originalPrice` (FLOAT64, NULLABLE): MSRP original price.
* `rating` (FLOAT64, NULLABLE): Average user star rating.
* `specifications` (JSON, REQUIRED): Dynamic attributes including `display`, `processor`, `ram`, `storage`, `battery_life`, `operating_system`, `weight`, `ports`, `camera`.

---

## 4. Security, Identity & Network Isolation
* **IAM Least Privilege:** The application runs under a dedicated service account (`catalog-agent-sa`) granted strictly:
  * `roles/bigquery.jobUser` (run queries)
  * `roles/bigquery.dataViewer` (read-only access to `catalog` dataset)
  * `roles/cloudtrace.agent` (write OpenTelemetry spans)
* **VPC Service Controls:** In production, Vertex AI and BigQuery resources are confined within an Argolis/VPC-SC perimeter preventing data exfiltration.
* **Scope Lock & Prompt Injection Defense:** System prompt enforces that off-topic requests (medical, legal, code generation) are immediately intercepted and safely refused.
