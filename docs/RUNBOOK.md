# 🛠️ Operational Runbook & Troubleshooting Guide

## 1. Service Health Checks
* **Liveness & Readiness Probe:** `GET /healthz` (Returns HTTP 200 with `{"status": "healthy"}`)
* **OpenAPI Documentation:** `GET /docs` (Interactive Swagger UI)

## 2. Common Alerts & Remediation

### Alert: Cloud Run Elevated Latency (>3.0s p95)
1. **Diagnosis:** Check Cloud Trace for breakdown between BigQuery SQL duration and Gemini API generation time.
2. **Remediation:**
   * If BigQuery latency is high: Ensure table partitions/clustering on `brand` and `category`.
   * If Gemini generation is slow: Verify `max_output_tokens` is bounded to 2048 and evaluate model tiering.

### Alert: HTTP 429 Too Many Requests (Rate Limits)
1. **Diagnosis:** Application reaching Gemini API quota limits in the Argolis region.
2. **Remediation:**
   * The `tenacity` exponential retry policy will automatically retry with jitter up to 3 attempts.
   * If persistent, request quota increase in GCP Console under IAM & Admin > Quotas > Generative AI API.

## 3. Rollback Automation
If a bad deployment occurs:
```bash
# List revisions
gcloud run revisions list --service=bestbuy-catalog-agent --region=us-central1

# Roll back traffic to previous stable revision
gcloud run services update-traffic bestbuy-catalog-agent \
  --to-revisions=PREVIOUS_REVISION_NAME=100 \
  --region=us-central1
```
