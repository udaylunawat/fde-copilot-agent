# 📜 Technical Specification: Best Buy Versus Catalog Comparison Agent
## Enterprise GEAP & Evaluation-Driven Architecture Standard

**Document ID:** SPEC-2026-08-20-BESTBUY-VERSUS  
**Target Repository:** `cloud-ai-fde/udaylunawat-fde-learning-resources` (`feat/versus-clone-gemini-flash`)  
**Project:** Best Buy Catalog Comparison Agent (Capstone Project 5 - eCommerce)  
**Track:** Google Enterprise Agent Platform (GEAP) L300 Standard  
**Target Quality Bar:** Level 3 - Proficient / Strong Pass across all 11 Capstone Competencies  
**Status:** Approved for Implementation  

---

## 1. System Overview & Problem Statement

### 1.1 Commercial & Technical Context
TechBuy Retailers (operating Best Buy's consumer electronics marketplace) manages over 500,000 active SKUs across high-consideration hardware categories (smartphones, laptops, tablets, OLED TVs, headphones, smartwatches). Shoppers face high friction Correlating multi-dimensional hardware trade-offs (e.g., Apple M4 Tandem OLED vs. Samsung Snapdragon Dynamic AMOLED 2X, AnTuTu benchmarks, peak nit brightness, battery watt-hours, and real-time promotional pricing).

The current implementation in `feat/versus-clone-gemini-flash` provides an outstanding **Versus.com UX comparison engine** (`versus_engine.py`), typeahead suggestions, 6-axis Radar charts, and A2A Agent Card interoperability. However, to meet the enterprise **Level 3 Capstone Rubric** and **GEAP L300 platform requirements**, the system must be upgraded to support:
1. **ADK 2.0 Task Delegation (`mode="single_turn"`)** to prevent unconstrained agent loop execution.
2. **Google Cloud Agent Gateway (`google_network_services_agent_gateway`)** with Private Service Connect (PSC) interfaces.
3. **Agent Platform Memory Bank (`PreloadMemoryTool`)** for cross-session shopper brand and budget personalization (CUJ 3).
4. **Google Model Armor Regional Templates (`fail_open: false`)** on ingress prompt sanitization and egress DLP redaction.
5. **BigQuery Search Index (`CREATE SEARCH INDEX product_text_idx`)** and `SEARCH(name, @term)` parameterized SQL.
6. **Continuous Quality Flywheel (EDD)**: 3-tier eval pyramid (`metrics.py`, SDK autoraters, adaptive rubrics) and a non-negotiable `agents-cli eval compare baseline.json candidate.json` regression gate in Cloud Build.
7. **Automated 10% Canary Traffic Shifting** with a 15-second health verification probe and instant rollback.

---

## 2. Quantitative North Star Performance & Operational SLOs

| Dimension | Metric Name | Production Target | Measurement Mechanism | Enforcement Mechanism |
| :--- | :--- | :--- | :--- | :--- |
| **Factual Spec Accuracy** | `ExactMatchMetric` (Prices & SKUs) | **100.0% Exact Match** | Deterministic Python AST (`metrics.py`) | Automated CI/CD Regression Gate |
| **Grounded Faithfulness** | `hallucination` (Vertex SDK) | **0.00** (Zero tolerance) | LLM-as-a-Judge Eval Gate | Automated Loss Clustering (`eval analyze`) |
| **Tool Execution Quality**| `multi_turn_tool_use_quality` | **$\ge 0.98$** | Adaptive Rubric (3-judge consensus) | ADK GEPA Prompt Optimization |
| **Task Completion Rate** | `multi_turn_task_success` | **$\ge 0.95$** | Multi-Turn User Simulator Suite | CI/CD Block on Regression (`eval compare`) |
| **End-to-End Latency** | p95 Latency SLA | **< 2.50s** (Strict SLA < 3.0s) | OpenTelemetry Distributed Spans | BigQuery Search Index + Context Caching |
| **Cold Start Overhead** | Instance Init Lag | **0.0 seconds** | `min_instance_count = 1` | Cloud Run / Agent Runtime Configuration |
| **Concurrency Capacity** | Requests per Container | **16 concurrent reqs** | 2 vCPU / 8GiB RAM @ Concurrency 16 | Locust Stress Testing (`tests/load_test/`) |
| **Deployment Safety** | Regression Delta | **$\Delta \le 0.00$** | `eval compare baseline candidate` | Cloud Build Native Build Breaker |
| **Backend Test Coverage**| Pytest Line Coverage | **> 80.0%** (Target $\ge 85\%$) | `pytest-cov --cov-fail-under=85` | Cloud Build Quality Gate Step |
| **Unit Economics Cost** | Cost per Comparison Query | **< $0.0050 / query** | BQ Scans + Vertex AI Token Metering | FinOps Token Pruning & Context Caching |

---

## 3. End-to-End System Architecture

```mermaid
graph TD
    %% Ingress Plane
    subgraph Ingress_Plane ["1. Client & Ingress Plane"]
        User([🛒 Online Shopper / Business User]) -->|HTTPS / WSS| CDN[Cloud CDN & Cloud Armor WAF]
        CDN -->|Authenticated Request| IAP[Identity-Aware Proxy / OAuth2]
    end

    %% Security Perimeter
    subgraph Security_Perimeter ["2. Enterprise Security Perimeter (VPC-SC Regular Perimeter)"]
        IAP -->|Forward Request| Gateway[Google Cloud Agent Gateway<br/>AGENT_TO_ANYWHERE Mode | PSC Interface]
        
        Gateway -.->|REQUEST_AUTHZ| IAM_Auth[IAM Caller Token Validation]
        Gateway -.->|CONTENT_AUTHZ| MA_In[Model Armor: Ingress Prompt Sanitizer<br/>Jailbreak / Injection Shield | failOpen=false]
        Gateway -.->|Intent Filter| SGP[Semantic Governance Policy<br/>Block Transactions / Confine to Comparison]
    end

    %% Compute Plane
    subgraph Compute_Plane ["3. Compute & Orchestration Plane (Google Cloud Run / Agent Runtime)"]
        Gateway ==>|Sanitized Payload| FastAPI[FastAPI Host Server - uvicorn / uvloop]
        
        subgraph Session_Memory ["State & Personalization"]
            FastAPI <-->|Session State| VASS[(Session State Store)]
            FastAPI <-->|Preload Preferences| MB[(Agent Platform Memory Bank<br/>Brand / Budget Affinities)]
        end

        subgraph ADK_Engine ["ADK 2.0 Coordinator & Versus Engine"]
            FastAPI --> Coordinator[CatalogCoordinatorAgent<br/>Gemini 3.5 Flash | mode='single_turn']
            Coordinator -->|request_task_query| QueryAgent[CatalogQueryAgent<br/>Gemini 3.5 Flash]
            QueryAgent -->|Parallel SEARCH| Tool_BQ[query_catalog Parameterized Tool]
            
            Coordinator -->|request_task_synthesize| VersusEngine[Versus Comparison Engine<br/>8-Category Scoring + 6-Axis Radar]
            VersusEngine -.->|Context-Cached Prompts| Cache[Vertex AI Context Cache<br/>Schema & Rubrics | 75% Discount]
            VersusEngine --> Guardrail[Deterministic Output Guardrail<br/>Python AST & Exact Match Matcher]
        end
    end

    %% Data & Model Layer
    subgraph Data_AI_Plane ["4. Data & AI Services Plane"]
        Tool_BQ ==>|1. Async Parallel SQL| BQ[(Google BigQuery: catalog.products<br/>Clustered + Search Indexed)]
        VersusEngine ==>|2. Cached Context Inference| Model_Pro[Vertex AI: Gemini 2.5 Pro / Flash]
        Guardrail -.->|3. Egress DLP Inspection| MA_Out[Model Armor: Egress Sanitizer<br/>PII & Schema Masking]
    end

    %% Egress
    MA_Out ==>|4. Verified Markdown & Versus JSON| CDN
    CDN ==>|5. Interactive Render| User

    %% Observability & Quality Flywheel
    subgraph Quality_Flywheel ["5. Observability & Quality Flywheel (EDD)"]
        FastAPI -->|OTel Traces (NO_CONTENT)| Trace[Google Cloud Trace]
        FastAPI -->|Async Event Stream| BQ_Tele[(BigQuery: catalog_analytics Dataset)]
        
        UserSim[User Simulator: eval dataset synthesize] --> GoldenDS[(Golden Evaluation Datasets)]
        GoldenDS --> EvalEngine[agents-cli eval generate & grade]
        EvalEngine --> LossAnalysis[agents-cli eval analyze<br/>Semantic Failure Clustering]
        LossAnalysis --> GEPA[ADK GEPA / agents-cli eval optimize]
        GEPA -.->|Prompt Improvements| Coordinator
    end

    %% DevOps & CI/CD
    subgraph DevOps_CICD ["6. DevOps, IaC & Quality-Gated CI/CD"]
        GitRepo[Git Repository: main] -->|Webhook Push| CB[Google Cloud Build]
        CB --> Stage1[Stage 1: Ruff / Bandit SAST]
        Stage1 --> Stage2[Stage 2: Pytest >= 85% Coverage]
        Stage2 --> Stage3[Stage 3: agents-cli eval grade]
        Stage3 --> Stage4[Stage 4: agents-cli eval compare Regression Gate]
        Stage4 --> Stage5[Stage 5: Terraform 1.9 Apply]
        Stage5 --> Stage6[Stage 6: 10% Canary Traffic Shift & Health Probe]
        Stage6 --> Compute_Plane
    end
```

---

## 4. File-by-File Component Architecture & Interfaces

### 4.1 Data & Storage Contracts

#### `data/schema.json` & `deployment/terraform/bigquery.tf`
- **Dataset**: `catalog` (Location: `us-central1`).
- **Table**: `products` partitioned by `DATE(updated_at)` and clustered by `category_id, brand, price`.
- **Search Index**: `CREATE SEARCH INDEX product_text_idx ON catalog.products(name, short_description, specifications)`.
- **Columns**:
  - `sku` (STRING, NOT NULL)
  - `name` (STRING, NOT NULL)
  - `brand` (STRING, NOT NULL)
  - `category_id` (STRING, NOT NULL)
  - `price` (NUMERIC, NOT NULL)
  - `regular_price` (NUMERIC, NOT NULL)
  - `on_sale` (BOOL, NOT NULL)
  - `short_description` (STRING)
  - `long_description` (STRING)
  - `specifications` (JSON, NOT NULL)
  - `rating` (FLOAT64)
  - `review_count` (INT64)
  - `in_stock` (BOOL, NOT NULL)
  - `updated_at` (TIMESTAMP, NOT NULL)

### 4.2 Data Models & Schema Contracts (`backend/src/models/schemas.py`)
- `ComparisonRequest`: Input query, `user_id`, `session_id`, `product_a`, `product_b`.
- `ProductSpecRecord`: Ground-truth BigQuery product row with parsed JSON specs.
- `CatalogJoinResult`: Structured join containing `matched_products`, `unmatched_queries`, and `requested_attributes`.
- `VersusScoreBreakdown`: Category scores for Display, Performance, Cameras, OS, Design, Connectivity, Battery, Value (0–100).
- `RadarPoint`: 6-axis spider chart data (`axis`, `score_a`, `score_b`).
- `VersusVerdict`: LLM persona recommendation (`executive_summary`, `recommendation_a`, `recommendation_b`, `value_verdict`).
- `ChatResponse`: Top-level response containing `response_markdown`, `products_compared`, `citations`, `verdict`, `radar_chart`, `execution_time_ms`.

### 4.3 Parameterized Search Tool (`backend/src/tools/catalog_tool.py`)
- **Signature**: `async def query_catalog(products: List[str], tool_context: ToolContext, category: Optional[str] = None, max_results: int = 5, include_descriptions: bool = False) -> Dict[str, Any]`
- **Implementation**:
  - Uses `asyncio.gather(*tasks)` in `loop.run_in_executor` to execute parallel SQL lookups with `SEARCH(name, @term)`.
  - Enforces `maximum_bytes_billed = 100 * 1024 * 1024` (100MB scan cap).
  - Dynamically strips `short_description` and `long_description` when `include_descriptions=False` (token pruning).
  - Writes immutable database rows to `tool_context.state["catalog_ground_truth"]`.

### 4.4 Multi-Agent Orchestrator (`backend/src/agent/catalog_agent.py`)
- Implements ADK 2.0 `CoordinatorAgent` with `mode="single_turn"`.
- Uses `PreloadMemoryTool()` to pull shopper brand affinities from the **Agent Platform Memory Bank**.
- Delegates entity lookup to `CatalogQueryAgent` (Gemini 3.5 Flash) via `request_task_query`.
- Delegates analysis to `ComparisonSynthesizerAgent` (Gemini 2.5 Pro with Context Caching) via `request_task_synthesize`.
- Calls `consolidate_memories_callback` post-turn to commit user preferences back to the Memory Bank.

### 4.5 Security & Model Armor (`backend/src/security/guardrails.py` & `deployment/terraform/model_armor.tf`)
- **Regional Model Armor Templates**:
  - `catalog-request-security-filter`: Ingress prompt injection, jailbreak, and PII filtering with `fail_open: false`.
  - `catalog-response-dlp-filter`: Egress PII and internal schema redaction with `fail_open: false`.
- **Semantic Governance Policy (SGP)**:
  - Intent classification filter intercepting transaction/checkout requests, safely deflecting to `bestbuy.com`.

### 4.6 Evaluation Harness (`tests/evals/`)
- `tests/evals/metrics.py`: Standalone Tier-1 Python AST functions:
  - `evaluate_exact_match(instance)`: Programmatically extracts 7-digit SKUs and price floats, returning `1.0` if 100% ground-truth match.
  - `evaluate_schema_compliance(instance)`: Verifies presence of Markdown table headers, Key Differences, and Value Verdict.
- `tests/evals/eval_config.yaml`: Multi-tier eval configuration for `multi_turn_task_success`, `multi_turn_tool_use_quality`, `hallucination`, and `catalog_comparison_rubrics` (`judge_model_sampling_count: 3`).
- `tests/evals/eval_golden_dataset.json`: Golden test cases covering CUJ 1 (2-way comparison), CUJ 2 (category filtering), CUJ 3 (memory personalization), and edge cases.

### 4.7 Infrastructure as Code (`deployment/terraform/`)
- `providers.tf`: Google & Google-Beta providers with GCS backend.
- `variables.tf`: `project_id`, `region`, `container_image`, `dataset_id`, `table_id`.
- `bigquery.tf`: BigQuery dataset, clustered/partitioned table, and `google_bigquery_search_index`.
- `iam.tf`: Least-privilege `catalog-agent-sa` service account.
- `model_armor.tf`: Model Armor request and response templates (`fail_open = false`).
- `vpc_gateway.tf`: `google_network_services_agent_gateway` with PSC network attachments and 30s `time_sleep` buffer.
- `cloudrun.tf`: Cloud Run v2 service with `min_instance_count = 1`, `cpu = "2000m"`, `memory = "8Gi"`, and `concurrency = 16`.
- `telemetry.tf`: `google_monitoring_dashboard` with latency, traffic, BigQuery scan, and container scaling widgets.

### 4.8 Quality-Gated CI/CD (`deployment/cloudbuild.yaml`)
- **Stage 1**: Ruff linter & Bandit security scanner.
- **Stage 2**: Pytest suite with `--cov-fail-under=85`.
- **Stage 3**: `agents-cli eval generate` & `agents-cli eval grade`.
- **Stage 4**: Non-negotiable regression gate: `agents-cli eval compare baseline.json candidate.json` (blocks builds if `exact_match < 0.98` or `task_success < 0.95`).
- **Stage 5**: Docker build & Artifact Registry push.
- **Stage 6**: Terraform apply provisioning infrastructure.
- **Stage 7**: 10% canary traffic migration with 15s health probe (`/healthz`) and automatic rollback on failure.

---

## 5. Requirements Traceability Matrix (RTM)

| Req ID | Requirement Description | Implementing Files | Verification Test / Gate | Rubric Competency |
| :--- | :--- | :--- | :--- | :--- |
| **REQ-01** | Parameterized BigQuery SQL with Search Indexing | `backend/src/tools/catalog_tool.py`, `deployment/terraform/bigquery.tf` | `tests/test_agent_tools.py` | Part B.2 (Data Engineering) |
| **REQ-02** | 100% Zero-Hallucination Spec Accuracy & Citations | `backend/src/agent/prompts.py`, `backend/src/agent/versus_engine.py` | `tests/evals/test_eval_accuracy.py` | Part B.2 / B.4 (Evals) |
| **REQ-03** | Sub-2.5s p95 Latency SLA & Zero Cold Starts | `backend/src/agent/callbacks.py`, `deployment/terraform/cloudrun.tf` | `tests/test_latency_sla.py`, `tests/benchmark_latency.py` | Part B.6 / B.7 (Reliability) |
| **REQ-04** | 3-Tier Security with Model Armor & SGP Filter | `backend/src/security/guardrails.py`, `deployment/terraform/model_armor.tf` | `tests/test_guardrails.py` | Part B.5 (Security) |
| **REQ-05** | ADK 2.0 Task Delegation (`mode="single_turn"`) | `backend/src/agent/catalog_agent.py`, `backend/src/models/schemas.py` | `tests/test_agent_orchestration.py` | Part B.1 (Agentic Systems) |
| **REQ-06** | Agent Platform Memory Bank Personalization (CUJ 3) | `backend/src/agent/callbacks.py`, `backend/src/agent/catalog_agent.py` | `tests/test_callbacks_caching.py` | Part B.1 (State & Memory) |
| **REQ-07** | Non-Negotiable CI/CD Regression Gate (`eval compare`)| `deployment/cloudbuild.yaml`, `tests/evals/metrics.py` | `tests/test_cicd_pipeline.py` | Part B.4 / B.8 (CI/CD & Evals) |
| **REQ-08** | Automated 10% Canary Traffic Shifting & Rollback | `deployment/cloudbuild.yaml`, `deployment/terraform/cloudrun.tf` | `deployment/cloudbuild.yaml` Step 7 | Part B.8 (DevOps & IaC) |
| **REQ-09** | OpenTelemetry Cloud Trace Spans (`NO_CONTENT`) | `backend/src/observability/tracing.py` | `tests/test_observability.py` | Part B.6 (Observability) |
| **REQ-10** | 100% Terraform IaC Codification | `deployment/terraform/*.tf` | `deployment/cloudbuild.yaml` Step 6 | Part B.8 (IaC) |
