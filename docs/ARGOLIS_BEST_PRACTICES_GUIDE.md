# 🛡️ Argolis Best Practices & Operational Guardrails

**Project:** Best Buy Catalog Comparison Agent (Capstone Project 5)  
**Target Environment:** Google Cloud Argolis Sandbox / Demonstration Environment  
**Reference Alignment:** [Argolis Management Documentation](https://g3doc.corp.google.com/company/teams/argolis/manage-my-environment.md?cl=head#provision-self-managed-organization) & [GCP Setup and Operations Guide](file:///usr/local/google/home/udaylunawat/Desktop/l300/capstone/project_5_ecommerce/docs/GCP_SETUP_AND_OPERATIONS_GUIDE.md)

---

## 📖 Executive Overview

Argolis is Google Cloud's centralized demonstration and sandbox environment. It enforces automated governance scripts, security scanners, and organization policies designed to protect internal infrastructure while enabling proof-of-concept testing.

Operating within an Argolis organization requires strict adherence to specific operational guardrails to prevent automated billing account suspension, policy rollbacks, or security escalations.

```
+----------------------------------------------------------------------------------------------------+
|                                    Argolis Governance Matrix                                       |
|                                                                                                    |
|  [ Central Governance Enforcers ] ---> Continuously reconciles Org-level Policies (Do Not Modify)  |
|  [ AutoVM / Tsunami Scanners   ] ---> Logs P1/P2 Vulnerability Bugs (Must Remediate within SLO)    |
|  [ Budget Guardrail ($2,000)    ] ---> Auto-suspends billing if monthly allowance is exceeded       |
|  [ Domain Restricted Sharing   ] ---> Restricts IAM identities to internal approved domains        |
+----------------------------------------------------------------------------------------------------+
```

---

## 1. 🏛️ Core Governance & Org Policy Rules

### Rule 1.1: Only Override Organization Policies at the **Project Level**
* **Argolis Mechanism:** Org-level policies are continuously enforced and reconciled by central automation background scripts. Any attempt to modify policies at the **Organization level will be automatically reverted**.
* **Best Practice:** Apply organization policy exceptions and overrides strictly at the **Project level** (`--project=$PROJECT_ID`).

```bash
# Correct: Project-level override
gcloud resource-manager org-policies disable-enforce compute.vmExternalIpAccess \
    --project=$PROJECT_ID

# Incorrect: Organization-level modification (Will be automatically reverted)
gcloud resource-manager org-policies disable-enforce compute.vmExternalIpAccess \
    --organization=$ORG_ID
```

### Rule 1.2: Never Modify Central Governance Identities
* Central administrative service accounts (such as `cloud-environments.google.com@appspot.gserviceaccount.com`) hold essential Organization Administrator, Org Policy Administrator, and Asset Inventory roles.
* **Critical Warning:** Removing IAM bindings or roles from central Argolis governance service accounts breaks automated compliance monitoring and triggers **automated billing account closure within 1 business day**.

---

## 2. 🔒 IAM, Keys & Domain Restricted Sharing (DRS)

### Rule 2.1: Domain Restricted Sharing (`iam.allowedPolicyMemberDomains`)
Argolis enforces DRS by default, blocking IAM grants to external, unapproved consumer identities (e.g., personal `@gmail.com` accounts or public `allUsers`).

* **Standard Demo Pattern (Recommended):** Create an IAM binding for native Argolis identities or specific service accounts (`roles/run.invoker`).
* **Public Demonstration / Kiosk Workaround (if `allUsers` is strictly required):**
  1. Temporarily override `iam.allowedPolicyMemberDomains` at the **Project level** to "Allow All".
  2. Apply the `allUsers` IAM binding to the Cloud Run service.
  3. **Immediately re-enable inheritance** from the parent organization to close the exposure window.

```bash
# Step 1: Temporarily allow all member domains at the project level
gcloud resource-manager org-policies set-policy --project=$PROJECT_ID allow_all_domains.yaml

# Step 2: Grant invoker permission to allUsers
gcloud run services add-iam-policy-binding bestbuy-catalog-agent \
    --region=$REGION \
    --member="allUsers" \
    --role="roles/run.invoker"

# Step 3: Immediately restore parent inheritance
gcloud resource-manager org-policies delete-policy iam.allowedPolicyMemberDomains --project=$PROJECT_ID
```

### Rule 2.2: Zero-Disk Service Account Key Management
* **No Exported JSON Keys:** Never export service account JSON keys (`sa-key.json`) to local workstations or repositories. Exporting is restricted by `iam.disableServiceAccountKeyExport`.
* **User-Managed Attached SAs:** Attach dedicated service accounts directly to Cloud Run (`catalog-agent-sa`) and Compute Engine instances.
* **Secret Manager Integration:** Store application secrets and credentials (such as `GEMINI_API_KEY`) directly in **Google Cloud Secret Manager**. If scripts generate temporary keys or certificates, automatically upload them to Secret Manager and immediately delete local temporary files (`rm -f`).

```bash
# Upload secret to Secret Manager and clean up local copy
gcloud secrets create GEMINI_API_KEY --replication-policy="automatic"
gcloud secrets versions add GEMINI_API_KEY --data-file="/path/to/token.txt"
rm -f /path/to/token.txt
```

### Rule 2.3: Avoid Default SAs with Primitive Roles
* `iam.automaticIamGrantsForDefaultServiceAccounts` prevents default Compute Engine/App Engine service accounts from receiving primitive `Editor` roles.
* Create least-privilege custom service accounts with granular roles:
  * `roles/bigquery.dataViewer`
  * `roles/bigquery.jobUser`
  * `roles/aiplatform.user`
  * `roles/cloudtrace.agent`
  * `roles/secretmanager.secretAccessor`

---

## 3. 🌐 Network & Compute Hardening

| Component | Insecure Pattern / Risk | Argolis Best Practice Guardrail |
| :--- | :--- | :--- |
| **VPC Topology** | Default VPC (`default`) | **Delete the default VPC**. Create a **custom-mode VPC** with subnets only in required regions (e.g., `us-central1`). Auto-mode allocates subnets in 30+ regions worldwide, multiplying attack surface if credentials leak. |
| **VM Public IPs** | Public external IPs (`compute.vmExternalIpAccess`) | Provision all VMs with internal-only IPs (`--no-address`). Use **Cloud NAT** for outbound package downloads. |
| **Firewall Ingress** | `0.0.0.0/0` broad ingress | Target rules dynamically using **network tags** (e.g., `target-tags=["http"]`) or specific service accounts. |
| **Cross-Org Peering**| Peering Argolis VPCs to customer VPCs | **Strictly Prohibited**. Connecting Argolis VPCs directly to customer production networks introduces cross-boundary compliance risks. |

### Network Hardening Quick-Commands
```bash
# 1. Delete default network
gcloud compute firewall-rules list --filter="network:default" --format="value(name)" | xargs -r gcloud compute firewall-rules delete --quiet
gcloud compute networks delete default --quiet

# 2. Create custom-mode VPC & regional subnet
gcloud compute networks create argolis-vpc --subnet-mode=custom
gcloud compute networks subnets create argolis-subnet-us-central1 \
    --network=argolis-vpc \
    --region=us-central1 \
    --range=10.10.0.0/24
```

---

## 4. 🗄️ Data Protection & Compliance

* **Zero Real Customer Data / Zero PII:** Real customer production data, proprietary customer schemas, or Personally Identifiable Information (PII) must **never** be ingested into or processed within Argolis.
* **Synthetic / Mock Datasets Only:** All BigQuery tables (e.g., `catalog.products`) must contain mock, synthetic, or public sample datasets (e.g., generated via `data/seed_data.py`).

---

## 5. 🛡️ Application Security, IAP & Gemini Enterprise

When exposing backend services, web UIs, or agent endpoints:

### Rule 5.1: Cryptographic JWT Assertion Verification (Prevent Header Spoofing)
Never rely solely on raw HTTP headers such as `X-Goog-Authenticated-User-Email` when services sit behind Identity-Aware Proxy (IAP). If IAP is bypassed, headers can be easily spoofed.
* Decode and cryptographically verify the `X-Goog-IAP-JWT-Assertion` header using Google's public key certificate endpoint:
  ```
  https://www.gstatic.com/iap/verify/public_key
  ```
* Validate the signature with `ES256` and verify that the `audience` matches your project's IAP OAuth Client ID.

### Rule 5.2: Secure Gemini Enterprise / Discovery Engine Invocation
When publishing agents to Gemini Enterprise (A2A network), grant invocation permissions exclusively to the Discovery Engine service agent rather than opening public access:

```bash
gcloud run services add-iam-policy-binding bestbuy-catalog-agent \
    --region=$REGION \
    --member="serviceAccount:service-${PROJECT_NUMBER}@gcp-sa-discoveryengine.iam.gserviceaccount.com" \
    --role="roles/run.servicesInvoker"
```

---

## 6. 💰 Billing, Budgets & Security Incident Response

### Spending Budget ($2,000 Limit)
* Argolis projects are provisioned with a default **$2,000 monthly spending allowance**.
* Exceeding the threshold automatically halts billing.
* **Cost Optimizations:**
  * Configure Cloud Run `min-instances: 0` so instances scale to zero when idle.
  * Avoid long-running, multi-core GPU/Compute Engine instances.
  * Use partitioned BigQuery tables to avoid full dataset scans.

### Security Vulnerability Bug SLOs
* Argolis runs automated scanners (AutoVM / Tsunami) that continuously audit projects.
* If a security bug is filed against your project:
  1. **Acknowledge and accept the bug immediately**.
  2. Remediate the issue within the designated priority SLA window (P1/P2).
  3. Failure to respond or remediate within the SLA will lead to **automated billing suspension**.

---

## 📋 Capstone Alignment: [`GCP_SETUP_AND_OPERATIONS_GUIDE.md`](file:///usr/local/google/home/udaylunawat/Desktop/l300/capstone/project_5_ecommerce/docs/GCP_SETUP_AND_OPERATIONS_GUIDE.md)

| Guide Task | Action in Project | Argolis Compliance Verdict |
| :--- | :--- | :--- |
| **Prerequisites** (Task 0) | Set `PROJECT_ID` and region `us-central1`. | ✅ Validated. Ensure project belongs to your Argolis org. |
| **Task 1: API Enablement** | Enables BigQuery, Cloud Run, Trace, AI Platform. | ✅ Compliant. |
| **Task 2: Least-Privilege IAM** | Dedicated SA `catalog-agent-sa` with discrete roles. | ✅ Compliant. No service account keys exported; no primitive `Editor`/`Owner` roles assigned. |
| **Task 3: BigQuery Dataset** | Creates `catalog.products` and runs `seed_data.py`. | ✅ Compliant. Uses 100% synthetic product catalog data (zero PII). |
| **Task 4: Secret Manager** | Ingests `GEMINI_API_KEY` into Secret Manager. | ✅ Compliant. Avoid committing `.env` or plain-text secrets to git. |
| **Task 5: Observability** | Instruments OpenTelemetry + Cloud Trace. | ✅ Compliant. Provides required telemetry for auditability. |
| **Task 6: Cloud Run Deployment** | Deploys backend container via Terraform. | ⚠️ Best Practice: Ensure `min_instance_count = 0` to preserve the $2,000 budget cap. |
| **Task 7: CI/CD Pipeline** | Automated Cloud Build with coverage gates. | ✅ Compliant. Uses least-privilege `CLOUDBUILD_SA_EMAIL`. |
| **Task 8: Gemini Enterprise** | Publishes agent to Agent Registry & Discovery Engine. | ✅ Compliant. Uses dedicated `gcp-sa-discoveryengine` service agent binding. |
| **Task 9: Evaluation Suite** | LLM-as-a-Judge regression tests with `gemini-3.5-flash`. | ✅ Compliant. |
