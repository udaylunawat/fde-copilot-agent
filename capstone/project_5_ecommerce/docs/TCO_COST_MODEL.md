# 💰 Total Cost of Ownership (TCO) & Parametric Financial ROI Model

**Project:** Best Buy Catalog Comparison Agent (Capstone Project 5)  
**Region:** `us-central1`  
**Model Architecture:** Gemini 3.5 Flash + ADK Multi-Tier Callback Caching + Cloud Run Serverless  

---

## 🧮 1. Parametric Total-Cost-of-Ownership Model

To support customized enterprise retail business cases, the total monthly cost of ownership is defined parametrically:

$$\text{Monthly TCO} = C_{\text{compute}} + C_{\text{inference}} + C_{\text{storage}} + C_{\text{telemetry}}$$

### Parametric Variables & Workload Definitions

| Variable | Definition | Retail Enterprise Baseline |
| :--- | :--- | :---: |
| $R$ | Total product comparison inquiries per month | 100,000 |
| $H$ | ADK callback cache hit rate on repeat device queries | **65% (0.65)** |
| $L_{\text{sec}}$ | Average Cloud Run compute billing seconds per request | 0.05s (cached) / 0.95s (uncached) |
| $T_{\text{in}}$ | Input tokens per comparison (with dynamic token pruning) | 450 tokens |
| $T_{\text{out}}$ | Output tokens generated (Markdown matrix + verdict narrative) | 350 tokens |
| $P_{\text{in}}$ | Gemini 3.5 Flash input token pricing per 1M tokens | $0.075 / 1M |
| $P_{\text{out}}$ | Gemini 3.5 Flash output token pricing per 1M tokens | $0.300 / 1M |
| $S_{\text{bq}}$ | Average BigQuery scan volume per uncached query | ~25 KB (indexed partition) |
| $D$ | Human inquiry deflection rate target | **75% (0.75)** |
| $C_{\text{human}}$ | Cost per human technical customer support phone/chat session | $3.50 |

---

## 📊 2. Unit Economics Breakdown per Comparison Query

With **Gemini 3.5 Flash** and **ADK Callback Caching**, the blended unit economics are:

| Cost Component | Pricing Formula / Rate | Uncached Query Cost | Cached Query Cost ($H=65\%$) | Blended Cost per Query |
| :--- | :--- | :--- | :--- | :--- |
| **Model Input Tokens** | $T_{\text{in}} \times P_{\text{in}} = 450 \times (\$0.075 / 10^6)$ | $0.0000338 | $0.0000000 | $0.0000118 |
| **Model Output Tokens**| $T_{\text{out}} \times P_{\text{out}} = 350 \times (\$0.300 / 10^6)$ | $0.0001050 | $0.0000000 | $0.0000368 |
| **BigQuery SQL Scan** | $S_{\text{bq}} \times (\$6.25 / 10^{12})$ | $0.0000002 | $0.0000000 | $0.0000001 |
| **Cloud Run Compute** | $L_{\text{sec}} \times \text{vCPU/RAM Rate}$ | $0.0000240 | $0.0000015 | $0.0000094 |
| **Cloud Trace & Logging**| Structured OpenTelemetry Spans | $0.0000050 | $0.0000020 | $0.0000031 |
| **BLENDED UNIT COST**| $\sum \text{Unit Costs}$ | **$0.000168** | **$0.0000035** | **$0.0000612 (~0.006¢)** |

---

## 📈 3. Scaled Enterprise Projections

| Monthly Volume ($R$) | Cached Volume (65%) | Uncached Volume (35%) | Total Monthly Cloud Cost |
| :--- | :--- | :--- | :---: |
| **100,000 queries** | 65,000 | 35,000 | **$6.12 / month** |
| **500,000 queries** | 325,000 | 175,000 | **$30.60 / month** |
| **1,000,000 queries**| 650,000 | 350,000 | **$61.20 / month** |

---

## 💰 4. Commercial ROI vs. Human Customer Support Operations

* **Scenario Baseline**: 100,000 technical product comparison inquiries per month.
* **Human Support Cost**: $100,000 \times \$3.50 = \mathbf{\$350,000.00 / \text{month}}$.
* **Deflected Volume by Agent (75%)**: 75,000 inquiries resolved self-service.
* **Monthly Deflection Cost Savings**: $75,000 \times \$3.50 = \mathbf{\$262,500.00 / \text{month}}$ (**$3.15M Annualized Savings**).
* **Total Cost of Comparison Agent**: **$6.12 / month**.
* **ROI Multiple**: **42,892x return on cloud investment**.
* **Customer Conversion Lift**: Instant side-by-side spec comparison drives a projected **+8% to +14% lift in eCommerce cart checkout rate**.
