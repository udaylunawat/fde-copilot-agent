# 💰 Total Cost of Ownership (TCO) & ROI Model

## 1. Unit Economics per Comparison Query

| Cost Component | Unit Metric | Unit Cost Rate | Typical Consumption per Query | Cost per Query |
| :--- | :--- | :--- | :--- | :--- |
| **Gemini 2.5 Pro (Input Tokens)** | 1M Tokens | $1.25 | ~800 tokens (query + schema + SQL rows) | $0.00100 |
| **Gemini 2.5 Pro (Output Tokens)** | 1M Tokens | $5.00 | ~400 tokens (Markdown table + verdict) | $0.00200 |
| **BigQuery SQL Scan** | 1 TB | $6.25 (First 1 TB free/mo) | ~50 KB scanned per indexed query | $0.00001 |
| **Cloud Run Serverless Compute** | 1 vCPU-sec | $0.00002400 | ~1.5 seconds compute time | $0.00004 |
| **Cloud Logging / Trace** | 1 GiB | $0.50 | ~5 KB per structured log span | $0.00001 |
| **TOTAL COST PER COMPARISON** | — | — | — | **$0.00306 (~0.3¢)** |

---

## 2. Monthly Operational Projections (100,000 Comparisons/Month)

* **Monthly AI Inference (Gemini 2.5 Pro):** $300.00
* **Monthly BigQuery Compute:** $1.00 (within free tier allowance)
* **Monthly Cloud Run Invocations:** $4.00
* **Monthly Observability & Tracing:** $1.00
* **Total Monthly GCP Cloud Spend:** **~$306.00 / month**

---

## 3. Commercial ROI vs. Human Sales/Support Inquiries

* **Human Customer Support Inquiry Cost:** Average **$3.50 – $5.00** per technical phone/chat support session.
* **Cost for 100,000 Inquiries with Human Staff:** **$350,000.00 / month**.
* **Cost with Best Buy Catalog Comparison Agent:** **$306.00 / month**.
* **Direct Cost Reduction:** **99.91% savings ($349,694 monthly cost deflection)**.
* **Conversion Rate Lift:** Estimated **+8% to +14%** conversion increase from instant side-by-side spec clarity.
