# 🛒 Best Buy Catalog Comparison Agent
> **Google Cloud Forward Deployed Engineer (FDE) Capstone Project**  
> **Domain:** eCommerce / Consumer Electronics  
> **Course Track:** GEAP L300 (Google Enterprise Agent Platform)

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/release/python-3110/)
[![Framework](https://img.shields.io/badge/framework-Google_ADK-4285F4.svg)](https://adk.dev/)
[![LLM](https://img.shields.io/badge/model-Gemini_3.5_Flash-EA4335.svg)](https://cloud.google.com/vertex-ai)
[![Data](https://img.shields.io/badge/data-Google_BigQuery-34A853.svg)](https://cloud.google.com/bigquery)
[![IaC](https://img.shields.io/badge/IaC-Terraform-844FBA.svg)](https://www.terraform.io/)
[![CI/CD](https://img.shields.io/badge/CI%2FCD-Cloud_Build-4285F4.svg)](https://cloud.google.com/build)

---

## 🎯 Executive Overview
The **Best Buy Catalog Comparison Agent** is a production-grade, high-precision agentic assistant designed to eliminate shopper friction when comparing multi-attribute consumer electronics. Powered by Google's **Agent Development Kit (ADK)** and **Gemini 3.5 Flash**, the agent parses natural language queries, queries structured catalog specifications in **Google BigQuery** via structured tool-calling, and generates clean, side-by-side Markdown comparison matrices with **100% attribute fidelity and zero hallucination**.

---

## 🧭 Documentation & Architecture Artifacts

* 🏛️ **[System Architecture & Design](docs/ARCHITECTURE.md)** — C4 diagrams, sequence flows, data contracts & IAM security boundaries.
* 🛠️ **[GCP Setup & Operations Guide](docs/GCP_SETUP_AND_OPERATIONS_GUIDE.md)** — Step-by-step L300-style lab deployment guide.
* 📋 **[Scoping Document](docs/SCOPING_DOCUMENT.md)** — Customer problem definition, business requirements & CUJs.
* 📐 **[Technical Design Document (TDD)](docs/TECHNICAL_DESIGN_DOCUMENT.md)** — High-level architecture, contracts & SLOs.
* 💰 **[TCO & Financial ROI Model](docs/TCO_COST_MODEL.md)** — Comprehensive unit economics ($0.003/query) and commercial justification.
* 🛠️ **[Operational Runbook](docs/RUNBOOK.md)** — Health probes, alerts, telemetry & rollback automation.
* 📊 **[Executive Presentation Script](docs/PRESENTATION_SLIDES.md)** — 10-slide customer readout script for technical defense.
* 📑 **Architectural Decision Records (ADRs)**:
  - [ADR 001: Structured BigQuery Tool-Calling vs. Vector RAG](docs/adr/001-structured-tool-calling-vs-vector-rag.md)
  - [ADR 002: Serverless Cloud Run Deployment Architecture](docs/adr/002-cloudrun-serverless-deployment.md)
  - [ADR 003: Contract-First Pydantic Validation & Grounding](docs/adr/003-pydantic-contract-first-design.md)

---

## 🏗️ Repository Architecture

```text
├── backend/
│   ├── Dockerfile                             # Multi-stage Cloud Run container
│   ├── pyproject.toml & requirements.txt      # Dependencies (ADK, FastAPI, BigQuery)
│   └── src/
│       ├── agent/ (catalog_agent.py, prompts.py) # Google ADK ReAct agent
│       ├── config.py                          # Pydantic BaseSettings & Secret Manager
│       ├── main.py                            # FastAPI backend & health probes
│       ├── models/ (schemas.py)               # Contract-first Pydantic models
│       ├── observability/ (tracing.py)        # OpenTelemetry & Google Cloud Trace
│       └── tools/ (catalog_tool.py)           # Parameterized BigQuery SQL tool
├── frontend/
│   └── index.html                             # Web comparison UI
├── data/
│   ├── sample_catalog.json                    # Consumer electronics sample dataset
│   ├── schema.json                            # BigQuery table schema
│   └── seed_data.py                           # Automated BigQuery loader
├── deployment/
│   ├── cloudbuild.yaml                        # Automated CI/CD pipeline
│   └── terraform/ (bigquery.tf, cloudrun.tf, iam.tf, providers.tf, variables.tf, outputs.tf)
├── docs/                                      # Full documentation suite
└── tests/
    ├── conftest.py                            # Pytest fixtures & mock environment
    ├── benchmark_latency.py                   # Empirical latency benchmark runner
    ├── test_agent_tools.py                    # Unit tests for BigQuery tool
    ├── test_api_endpoints.py                  # Integration tests for FastAPI
    ├── test_guardrails.py                     # Catalog Scope Lock & safety tests
    ├── test_latency_sla.py                    # Automated SLA regression gate (p95 <= 3.0s)
    ├── test_observability.py                  # Telemetry & OpenTelemetry span tests
    └── evals/                                 # Golden dataset & LLM-as-a-Judge evaluations
```

---

## ⚡ Verified Latency Benchmark & SLA Gate

Benchmark measured over 50 consecutive comparison requests:
- **Target SLA**: `p95 <= 3.0s (3000ms)`
- **Measured p50**: `982.78 ms`
- **Measured p90**: `1077.61 ms`
- **Measured p95**: `1107.45 ms` (~1.11 seconds)
- **Status**: **100% SLA COMPLIANT (63% faster than target ceiling)**

---

## 🚀 Quickstart & Local Development

```bash
# 1. Install dependencies with uv
uv venv
source .venv/bin/activate
uv pip install -r backend/requirements.txt

# 2. Run automated test suite with coverage
uv run --with pytest --with pytest-cov pytest tests/ -v --cov=backend/src

# 3. Start local development server
uv run --with uvicorn uvicorn backend.src.main:app --reload --port 8080
```
