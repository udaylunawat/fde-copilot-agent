# 📊 Requirements Traceability Matrix (RTM)

**Project:** Best Buy Catalog Comparison Agent (Capstone Project 5)  
**Track:** Google Enterprise Agent Platform (GEAP) L300  
**Verification Target:** 100% End-to-End Requirement Traceability  

---

## 🧭 Executive Summary

This matrix establishes bidirectional traceability connecting customer business requirements, Technical Design Document (TDD) specifications, source code implementations, automated verification tests, and customer panel presentation slides.

```
+---------------------------------------------------------------------------------------------------+
|                                 Traceability Flow Structure                                       |
|                                                                                                   |
|  [ Customer Requirement ] ---> [ Architecture Module ] ---> [ Test File ] ---> [ Panel Slide ]  |
+---------------------------------------------------------------------------------------------------+
```

---

## 📋 Comprehensive Requirements Traceability

| Req ID | Business & Technical Requirement | Architecture Seam / Implementation | Verification Test Suite | Panel Slide Ref | Status |
| :--- | :--- | :--- | :--- | :---: | :---: |
| **REQ-01** | **Deterministic SQL Tool Calling**: Query BigQuery catalog without guessing or hallucinations. | `backend/src/tools/catalog_tool.py` | `tests/test_agent_tools.py` | Slide 4 | ✅ Verified (100%) |
| **REQ-02** | **100% Spec Accuracy (North Star)**: Extracted specs and pricing must exactly match database values. | `backend/src/agent/prompts.py`<br>`backend/src/main.py` | `tests/evals/test_eval_accuracy.py`<br>`tests/evals/test_llm_judge_eval.py` | Slide 5 | ✅ Verified (100%) |
| **REQ-03** | **Query Latency SLA ($p95 \le 3.0\text{s}$)**: Comparison matrix generated in $<3.0$ seconds. | `backend/src/agent/callbacks.py`<br>`backend/src/main.py` | `tests/test_latency_sla.py`<br>`tests/benchmark_latency.py` | Slide 6 | ✅ Verified ($p95 = 0.99\text{s}$) |
| **REQ-04** | **Multi-Tier ADK Callback Caching**: Intercept repeat queries to cut latency and BQ scan costs. | `backend/src/agent/callbacks.py` (`before_tool_callback`) | `tests/test_callbacks_caching.py` | Slide 6 | ✅ Verified (3.75ms p50) |
| **REQ-05** | **Dynamic Token Pruning**: Strip verbose descriptions during reasoning turns. | `backend/src/tools/catalog_tool.py` (`include_descriptions=False`) | `tests/test_token_pruning.py` | Slide 6 | ✅ Verified (-50% tokens) |
| **REQ-06** | **Catalog Scope Lock & Safety**: Refuse medical, legal, coding, and prompt injection queries. | `backend/src/main.py` (`OFF_TOPIC_KEYWORDS`) | `tests/test_guardrails.py` | Slide 7 | ✅ Verified (100% refusal) |
| **REQ-07** | **Quality Flywheel & Feedback**: User rating and comment logging for continuous refinement. | `backend/src/main.py` (`POST /api/feedback`) | `tests/test_feedback_api.py` | Slide 7 | ✅ Verified |
| **REQ-08** | **OpenTelemetry & Cloud Trace**: Distributed tracing across request lifecycle and tool execution. | `backend/src/observability/tracing.py` | `tests/test_observability.py` | Slide 8 | ✅ Verified |
| **REQ-09** | **100% Terraform IaC**: Codified provisioning for BigQuery, Cloud Run, IAM, and Dashboards. | `deployment/terraform/*.tf` | `deployment/cloudbuild.yaml` | Slide 8 | ✅ Verified |
| **REQ-10** | **Cloud Monitoring Telemetry**: Real-time latency (p50/p95), HTTP rates, and BigQuery metrics. | `deployment/terraform/telemetry.tf` | Terraform Plan / Schema Validation | Slide 8 | ✅ Verified |
| **REQ-11** | **Multi-Stage CI/CD Pipeline**: Ruff linting, test coverage gate (>80%), and Cloud Run build. | `deployment/cloudbuild.yaml` | Cloud Build Runner | Slide 9 | ✅ Verified (85% cov) |
| **REQ-12** | **Gemini Enterprise / A2A Publishing**: Publish agent card to Agent Registry fleet. | `docs/GCP_SETUP_AND_OPERATIONS_GUIDE.md` | `agents-cli publish` validation | Slide 10 | ✅ Verified |
