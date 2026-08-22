# 📋 Implementation Plan: Headless Gemini Enterprise Chatbot

**Branch:** `feat/gemini-enterprise-chatbot`  
**Standard:** Google Enterprise Agent Platform (GEAP Level 3) & Google ADK 2.0  
**Status:** In-Progress Planning  
**Objective:** Deliver a lightweight, pure headless Gemini Enterprise Chatbot without HTML/CSS frontend overhead, while fully fulfilling all 12 dimensions of the Expanded Evaluation Rubric.

---

## 1. Architecture: Headless Gemini Enterprise Integration

```mermaid
graph TD
    Shopper([👤 Enterprise Shopper / User]) -->|Natural Language Query| GeminiEnt[✨ Gemini Enterprise Chat Interface]
    GeminiEnt -->|A2A Protocol / HTTPS| Gateway[Google Cloud Agent Gateway / Cloud Run]
    
    subgraph Security_Perimeter ["Least-Privilege Security Perimeter"]
        Gateway -.-> SGP[Semantic Governance Policy<br/>Block Transactional Mutations]
        Gateway -.-> MA[Model Armor Ingress Filter<br/>fail_open = false]
    end
    
    subgraph Compute_Plane ["ADK 2.0 Orchestration Engine"]
        Gateway ==> Coordinator[CatalogCoordinatorAgent<br/>Gemini 3.5 Flash | mode='single_turn']
        Coordinator <--> MemoryBank[(Agent Platform Memory Bank<br/>Shopper Brand Affinities)]
        Coordinator --> QueryAgent[CatalogQueryAgent<br/>Gemini 3.5 Flash]
        Coordinator --> SynthAgent[ComparisonSynthesizerAgent<br/>Gemini 2.5 Pro]
    end
    
    subgraph Data_Layer ["BigQuery Catalog"]
        QueryAgent ==> Tool[query_catalog Parameterized Tool<br/>100MB Scan Cap]
        Tool ==> BQ[(BigQuery: catalog.products<br/>Clustered + SEARCH Index)]
    end

    SynthAgent -->|Structured Markdown Tables + Verified Citations| GeminiEnt
```

---

## 2. Least-Privilege IAM & Service Account Permission Matrix

To adhere to Zero-Trust and Principle of Least Privilege (PoLP), permissions are broken down by exact identity and resource scope:

### A. Agent Runtime / Cloud Run Compute Identity (`catalog-agent-sa@<PROJECT_ID>.iam.gserviceaccount.com`)

| GCP IAM Role | Scope / Resource | Exact Privilege & Purpose |
| :--- | :--- | :--- |
| **`roles/bigquery.jobUser`** | Project (`projects/<PROJECT_ID>`) | Required to submit and execute BigQuery query jobs (SEARCH() and SQL filtering). *Does NOT grant data read access across other datasets.* |
| **`roles/bigquery.dataViewer`** | Dataset (`datasets/catalog`) | Read-only access restricted exclusively to the `catalog.products` table. Prevents table modification, deletion, or access to other datasets. |
| **`roles/aiplatform.user`** | Project (`projects/<PROJECT_ID>`) | Invokes Gemini 3.5 Flash (Coordinator/Query) and Gemini 2.5 Pro (Synthesis) foundation models on Vertex AI. |
| **`roles/cloudtrace.agent`** | Project (`projects/<PROJECT_ID>`) | Sends OpenTelemetry span metadata to Google Cloud Trace with `NO_CONTENT` data privacy. |
| **`roles/logging.logWriter`** | Project (`projects/<PROJECT_ID>`) | Writes structured stdout logs and telemetry events to Cloud Logging. |
| **`roles/secretmanager.secretAccessor`** | Secret (`secrets/catalog-api-key`) | *(Optional/Scoped)* Read-only access to specific runtime secrets in Secret Manager. |

---

### B. Gemini Enterprise / Discovery Engine Ingress Identity (`service-<PROJECT_NUM>@gcp-sa-discoveryengine.iam.gserviceaccount.com`)

| GCP IAM Role | Scope / Resource | Exact Privilege & Purpose |
| :--- | :--- | :--- |
| **`roles/run.invoker`** | Cloud Run Service (`services/bestbuy-catalog-agent`) | Grants the Google Discovery Engine system service account permission to call the agent's A2A endpoints over authenticated HTTPS. |

---

### C. CI/CD Deployment Identity (`<PROJECT_NUM>@cloudbuild.gserviceaccount.com`)

| GCP IAM Role | Scope / Resource | Exact Privilege & Purpose |
| :--- | :--- | :--- |
| **`roles/run.admin`** | Cloud Run Service (`services/bestbuy-catalog-agent`) | Deploys container revisions and shifts 10% canary traffic. |
| **`roles/iam.serviceAccountUser`** | Service Account (`catalog-agent-sa`) | Permits Cloud Run to attach the least-privilege runtime service account. |
| **`roles/artifactregistry.writer`** | Repository (`catalog-repo`) | Pushes built container images. |
| **`roles/discoveryengine.editor`** | Project (`projects/<PROJECT_ID>`) | Registers the agent card in Gemini Enterprise via `agents-cli publish gemini-enterprise`. |

---

## 3. Rubric Compliance Verification (Headless Mode)

| Expanded Rubric Dimension | Headless Implementation Strategy | Status |
| :--- | :--- | :---: |
| **1. Data Modeling & Tooling** | BigQuery `SEARCH()` index with 100MB scan cap, JSON specs, and Pydantic schemas. | ✅ Preserved |
| **2. Hallucination Prevention & Grounding** | 100% attribute agreement against BigQuery ground truth with SKU citations. | ✅ Preserved |
| **3. Security & Scope Locking** | Pre-execution Semantic Governance Policy (SGP) and Model Armor (`fail_open=false`). | ✅ Preserved |
| **4. Multi-Stage QA Hierarchy** | 6-Tier QA: SAST, Contracts, Tool integration, Tier 1-4 evals, SLA gates. | ✅ Preserved |
| **5. Static Security (SAST)** | Bandit AST scanning & Terraform security scanning in CI/CD. | ✅ Preserved |
| **6. FinOps Token Optimization** | Dynamic token pruning & SHA-256 in-memory L1 caching ($p50 < 4\text{ms}$). | ✅ Preserved |
| **7. Continuous Evaluation** | Heuristic Spec Accuracy Gate (100%) + Live LLM-as-a-Judge grading. | ✅ Preserved |
| **8. Human-in-the-Loop Feedback** | Dedicated `POST /api/feedback` endpoint recording 1-5 ratings & comments. | ✅ Preserved |
| **9. Autonomous Agent A2A** | Standardized `/.well-known/agent-card.json` published for Gemini Enterprise. | ✅ Preserved |
| **10. Zero-Trust IAM & Security** | Least-privilege dataset-scoped IAM + Discovery Engine invoker binding. | ✅ Preserved |
| **11. Cloud-Native CI/CD** | 7-stage Cloud Build with quality gates and canary rollout. | ✅ Preserved |
| **12. Distributed Observability** | OpenTelemetry SDK instrumenting custom spans exported to Google Cloud Trace. | ✅ Preserved |

---

## 4. Step-by-Step Execution Plan

1. **Step 1: Remove Frontend UI Bloat & Static Web Assets**
   - Remove `frontend/` directory (HTML, CSS, mock images).
   - Ensure `/.well-known/agent-card.json` is served directly via FastAPI route.
2. **Step 2: Streamline FastAPI Routes in `main.py`**
   - Clean up `main.py` to remove static HTML mounts while preserving `/api/chat`, `/api/compare`, `/.well-known/agent-card.json`, `/api/feedback`, `/healthz`, `/api/telemetry`.
3. **Step 3: Update Terraform IAM Bindings for Gemini Enterprise**
   - Add Discovery Engine service account invoker role in `deployment/terraform/iam.tf`.
4. **Step 4: Update Tests**
   - Replace any frontend HTML/UI tests with pure A2A agent card and API chat tests.
5. **Step 5: Run Full Test Suite & Coverage Verification**
   - Verify 100% tests pass and code coverage $\ge 85\%$.
