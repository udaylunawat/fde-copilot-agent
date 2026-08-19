# 📋 Production Enhancement Plan & Engineering Specification

**Project:** Best Buy Catalog Comparison Agent (Capstone Project 5)  
**Methodology:** Clean-Room Development & Specification-Driven Engineering  
**Target Standard:** Google Enterprise Agent Platform (GEAP) L300 Master Standard  

---

## 🎯 1. Clean-Room Development Principles

To guarantee intellectual property integrity, zero cross-contamination, and production-grade engineering rigor, all enhancements adhere to the **Clean-Room Development Protocol**:

1. **Specification-Driven**: Every component is built strictly against published technical specifications, interface contracts (Pydantic), and open Google Cloud documentation.
2. **Zero Code Copying**: Code is written from first principles; peer repositories are referenced solely for architectural patterns, metrics, and functional gap identification.
3. **Contract-First Isolation**: Independent modules communicate through immutable data contracts (JSON schemas & Pydantic models).
4. **Deterministic Reproducibility**: 100% mocked offline test suite ensuring automated verification without external cloud dependencies.
5. **Traceable Verification**: Every business requirement is mapped to an automated test case, metric threshold, and architectural decision record (ADR).

```
+---------------------------------------------------------------------------------------------------------+
|                                    Clean-Room Architecture Lifecycle                                    |
|                                                                                                         |
|  [ Customer Requirements ] ---> [ Pydantic Contracts ] ---> [ ADK Core Engine ] ---> [ Quality Gates ]  |
|            |                              |                         |                        |          |
|      (Scoping / CUJs)             (OpenAPI / Schemas)        (Callbacks & Cache)        (Pytest & SLA)  |
+---------------------------------------------------------------------------------------------------------+
```

---

## 🏗️ 2. Architectural Gap Analysis & Benchmark Scorecard

Based on the comparative analysis against peer capstone repositories (`alpineda`, `stvwhite`, `bobbymatthews`, `otazic`, `yrvij`), here is our enhancement roadmap:

| Dimension | Current Baseline | Target Enhanced State | Target Metric / Outcome |
| :--- | :--- | :--- | :--- |
| **1. Tool Caching** | Static local mock fallback | **ADK Callback Interception Layer (`before_tool_callback`)** with TTL cache & Memorystore | Sub-200ms latency on repeated queries; 90% BigQuery cost reduction |
| **2. Token Optimization** | Full schema returned in prompts | **Dynamic Token Pruning** (`include_descriptions=False` during reasoning turns) | 50% reduction in prompt input tokens |
| **3. Traceability** | Scoping Document & TDD | **Requirements Traceability Matrix (RTM)** (Requirements $\to$ Code $\to$ Tests $\to$ Deck) | 100% requirement verification coverage |
| **4. Telemetry in IaC** | OpenTelemetry Tracer module | **Terraform-Codified Cloud Monitoring Dashboard (`telemetry.tf`)** | Live p50/p95/p99, token rates, and query metrics in GCP Console |
| **5. Quality Flywheel** | Heuristic & LLM Judge scripts | **Live User Feedback Endpoint (`/api/feedback`) + ADK Eval Spec (`eval.test.json`)** | Direct integration with `agents-cli eval` and continuous feedback logging |
| **6. Query Engine** | SQL `LIKE %term%` matching | **BigQuery Native `SEARCH()` & Sanitization** | Robust tokenized matching across nested JSON specs |
| **7. Parametric TCO** | Static Unit Cost Table | **Parametric Mathematical Cost Equation** | Dynamic financial modeling for custom enterprise workloads |

---

## 📐 3. Detailed Engineering Specifications

### 🧩 Module 1: ADK Callback Interception & Multi-Tier Caching

#### Problem Statement
Currently, every tool invocation executes database query logic. For popular comparisons (e.g. *"iPad Pro vs Galaxy Tab S9"*), repeated database queries create unnecessary latency and BigQuery billing costs.

#### Technical Specification
Implement Google ADK's native callback hooks (`before_tool_callback`, `after_tool_callback`) in `backend/src/agent/callbacks.py`:
1. **Cache Key Normalization**: Lowercase, trimmed, and alphabetically sorted product search terms.
2. **L1 In-Memory Cache**: Fast in-process dictionary with configurable TTL (default 10 minutes) and thread-safe lock.
3. **L2 Memorystore (Redis) Interface**: Optional Redis client for multi-replica Cloud Run deployments.
4. **Short-Circuit Logic**: If cache hit occurs in `before_tool_callback`, return cached dictionary immediately, bypassing `query_catalog` execution.

```python
# Specification Signature
async def before_tool_callback(
    tool: BaseTool, 
    args: dict[str, Any], 
    tool_context: ToolContext
) -> Optional[dict[str, Any]]:
    """Inspects cache. If hit, returns data directly to short-circuit execution."""
    ...
```

---

### ✂️ Module 2: Token Pruning & Prompt Context Optimization

#### Problem Statement
Returning long product descriptions (`longDescription`, marketing blurbs) into the LLM context during multi-step reasoning inflates token costs and adds 200–400ms to model generation times.

#### Technical Specification
1. Update `CatalogQueryInput` schema with an internal flag: `include_descriptions: bool = False`.
2. When the ADK agent invokes `query_catalog`, only essential comparison specifications (`price`, `display`, `processor`, `ram`, `storage`, `battery_life`) are injected into the model turn.
3. When the user requests the final formatted response, descriptions are populated in the structured JSON payload for the frontend UI cards.

---

### 📊 Module 3: Requirements Traceability Matrix (RTM)

#### Problem Statement
Panel examiners need unambiguous proof that every Customer User Journey (CUJ) and Technical Design requirement is fulfilled and tested.

#### Technical Specification
Create `docs/REQUIREMENTS_TRACEABILITY_MATRIX.md` with strict bidirectional mapping:

| Requirement ID | Business / Technical Requirement | Code Implementation | Automated Test File | Slide / Deck Reference |
| :--- | :--- | :--- | :--- | :---: |
| **REQ-01** | Structured BigQuery Catalog Tool Calling | `backend/src/tools/catalog_tool.py` | `tests/test_agent_tools.py` | Slide 4 |
| **REQ-02** | Zero Product Specification Hallucinations | `backend/src/agent/prompts.py` | `tests/evals/test_eval_accuracy.py` | Slide 5 |
| **REQ-03** | Query Latency SLA ($p95 \le 3.0\text{s}$) | `backend/src/main.py` | `tests/test_latency_sla.py` | Slide 6 |
| **REQ-04** | Off-Topic & Injection Catalog Scope Lock | `backend/src/main.py` | `tests/test_guardrails.py` | Slide 7 |
| **REQ-05** | 100% Terraform IaC Codification | `deployment/terraform/*.tf` | `deployment/cloudbuild.yaml` | Slide 8 |
| **REQ-06** | OpenTelemetry Distributed Tracing | `backend/src/observability/` | `tests/test_observability.py` | Slide 9 |

---

### 📈 Module 4: Terraform Cloud Monitoring Dashboard (`telemetry.tf`)

#### Problem Statement
Operational excellence requires pre-configured monitoring dashboards deployed alongside infrastructure via Terraform.

#### Technical Specification
Create `deployment/terraform/telemetry.tf` defining a `google_monitoring_dashboard`:
1. **Widget 1 (Latency)**: Line chart of Cloud Run request latencies ($p50, p95, p99$).
2. **Widget 2 (Traffic & Status)**: Stacked bar chart of HTTP response codes (`200 OK`, `4xx`, `5xx`).
3. **Widget 3 (BigQuery Cost)**: BigQuery bytes scanned and query execution counts.
4. **Widget 4 (Instance Count)**: Active Cloud Run container instances (0-to-N autoscaling).

---

### 🔄 Module 5: Human-in-the-Loop Feedback API & ADK Eval Spec

#### Problem Statement
L300 Module 4 mandates a continuous Quality Flywheel with human feedback ingestion and ADK native evaluation support.

#### Technical Specification
1. **Endpoint `POST /api/feedback`**:
   - Accepts `session_id`, `query`, `rating` (`1` for thumbs up, `-1` for thumbs down), and optional `comment`.
   - Logs feedback to Cloud Logging and BigQuery telemetry sink for ongoing model refinement.
2. **ADK Evaluation Configuration (`tests/evals/adk_catalog_eval.test.json`)**:
   - Standardized ADK test manifest format allowing execution via `agents-cli eval`.

---

### 💰 Module 6: Parametric Mathematical TCO Model

#### Problem Statement
Replacing static cost estimates with a dynamic formula that accounts for variable enterprise workload inputs.

#### Technical Specification
Codify the parametric equation in `docs/TCO_COST_MODEL.md`:

$$\text{Total Monthly TCO} = C_{\text{compute}} + C_{\text{model}} + C_{\text{data}} + C_{\text{telemetry}}$$

Where:
* $C_{\text{compute}} = R \times \left( L_{\text{sec}} \times \text{vCPU cost} + \text{RAM cost} \right) + \text{Request Invocations}$
* $C_{\text{model}} = R \times \left[ T_{\text{in}} \times P_{\text{in}} + T_{\text{out}} \times P_{\text{out}} \right]$
* $C_{\text{data}} = R_{\text{uncached}} \times (\text{Bytes scanned} \times P_{\text{BQ}}) + \text{Storage}$
* $C_{\text{telemetry}} = R \times (\text{Trace spans} \times P_{\text{Trace}} + \text{Log volume} \times P_{\text{Log}})$

---

## 📅 4. Phased Implementation Roadmap

```
+------------------------------------------------------------------------------------+
|  Phase 1: Performance & Caching (ADK Callbacks, TTL Cache, Token Pruning)          |
|  Phase 2: Enterprise Telemetry (Terraform Dashboard & Feedback API)               |
|  Phase 3: Advisory & Compliance (RTM Matrix, Parametric TCO, ADK Eval JSON)        |
|  Phase 4: Automated Verification & Latency Benchmarking                            |
+------------------------------------------------------------------------------------+
```

### Phase 1: Performance & Caching Optimization
- [ ] Create `backend/src/agent/callbacks.py` with `before_tool_callback` and `after_tool_callback`.
- [ ] Implement deterministic key normalization and in-memory TTL caching.
- [ ] Update `backend/src/tools/catalog_tool.py` to support `include_descriptions` token pruning.

### Phase 2: Telemetry & Quality Flywheel
- [ ] Create `deployment/terraform/telemetry.tf` with Cloud Monitoring dashboard definition.
- [ ] Implement `POST /api/feedback` endpoint in `backend/src/main.py`.
- [ ] Create `tests/evals/adk_catalog_eval.test.json` for `agents-cli eval` compatibility.

### Phase 3: Advisory & Compliance Documentation
- [ ] Create `docs/REQUIREMENTS_TRACEABILITY_MATRIX.md`.
- [ ] Update `docs/TCO_COST_MODEL.md` with parametric cost equations.
- [ ] Refresh `docs/PRESENTATION_SLIDES.md` with RTM and latency evidence.

### Phase 4: Verification & Benchmarking
- [ ] Run full 18+ Pytest suite with `--cov-fail-under=80`.
- [ ] Re-run `tests/benchmark_latency.py` to demonstrate cache-accelerated sub-200ms repeat latency.
