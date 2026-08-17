# 🎤 10-Slide Panel Presentation Script & Talking Points

## Slide 1: Title & Introduction
* **Title:** Best Buy Catalog Comparison Agent — Precision AI for Consumer Electronics
* **Presenter:** Forward Deployed Engineer (FDE)
* **Goal:** Present production-ready architecture, live working code, and commercial value for enterprise retail.

## Slide 2: The Retail Problem & Shopper Friction
* **The Pain:** Electronics shoppers face decision paralysis when comparing specs across laptops, tablets, and phones.
* **The Business Impact:** Cart abandonment, high deflection costs ($3.50/human support session), and lost revenue.

## Slide 3: Solution Architecture Overview
* **Walkthrough:** Walk through C4 diagram. Shopper query -> React UI -> Cloud Run FastAPI -> ADK Catalog Agent -> BigQuery SQL Tool -> Gemini 2.5 Pro synthesis.

## Slide 4: Why Structured SQL Tool-Calling over Vector RAG?
* **ADR 001 Defense:** Vector search on messy text runs high risk of price hallucination. BigQuery SQL tool calling guarantees 100% attribute fidelity and real-time catalog price reflection.

## Slide 5: Live Demonstration
* **Scenario 1:** *Compare iPad Pro 11 M4 vs. Samsung Galaxy Tab S9*.
* **Scenario 2:** *MacBook Pro 14 M3 Pro vs. Dell XPS 14*.
* **Guardrail Demo:** *Asking off-topic question to trigger safe Catalog Scope Lock*.

## Slide 6: Security & Least-Privilege IAM
* Custom Service Account `catalog-agent-sa` scoped strictly to `roles/bigquery.jobUser` and `roles/bigquery.dataViewer`.
* Prompt injection defense with Catalog Scope Lock.

## Slide 7: Quality Flywheel & Dual-Layer Evals
* **Deterministic Gates:** Pytest with mocked BigQuery client enforcing >80% coverage.
* **Heuristic Spec Match:** 100% price/spec agreement against verified golden dataset.
* **Semantic Evals:** LLM-as-a-judge for faithfulness.

## Slide 8: DevOps, IaC & Cloud Run Deployment
* 100% codified in Terraform (`bigquery.tf`, `cloudrun.tf`, `iam.tf`).
* Automated Cloud Build CI/CD: Lint -> Pytest -> Docker Build -> Terraform Apply.

## Slide 9: Total Cost of Ownership (TCO) & Business ROI
* **Unit Cost:** ~$0.003 (less than 1/3 of a cent per comparison).
* **ROI:** 99.9% cost reduction compared to human support channels with sub-3s response time.

## Slide 10: Futures & Production Roadmap
* **Phase 2:** Real-time inventory sync with Cloud Spanner.
* **Phase 3:** Visual product comparison with Gemini Flash Vision.
* **Phase 4:** Deep customer personalization via Vertex AI Feature Store.
