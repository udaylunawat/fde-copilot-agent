# 🛠️ GCP Production & Argolis Operations Guide (L300 Aligned)

**Project:** Best Buy Catalog Comparison Agent (Capstone Project 5)  
**Target Environment:** Google Cloud Platform (GCP) / Argolis Self-Managed Org (`udaylunawat.altostrat.com`)  
**Alignment:** GEAP L300 Curriculum (Modules 1–6) & Google ADK Best Practices  

---

## 📖 Architecture Overview

```
+---------------------------------------------------------------------------------------------------------+
|                                    GCP / Argolis Production Architecture                                |
|                                                                                                         |
|  [ Gemini Enterprise / A2A ] <---> [ Cloud Run: FastAPI + ADK ] <---> [ BigQuery: catalog.products ]    |
|                                                |                                                        |
|                                     +----------+----------+                                             |
|                                     |                     |                                             |
|                              [ Cloud Trace ]      [ Secret Manager ]                                    |
|                                     |                                                                   |
|                         [ Cloud Monitoring Dashboard ]                                                  |
+---------------------------------------------------------------------------------------------------------+
```

---

## 🌐 Section 0: Complete Argolis Self-Managed Organization (SMO) Setup

In an **Argolis Self-Managed Organization (SMO)**, governance follows a two-tier identity model:
1. **Super Admin Identity (`admin@udaylunawat.altostrat.com`)**: Owns the organization and $2,000 funding account. Used for project provisioning and IAM delegation.
2. **Developer User Identity (`udaylunawat@gcp.altostrat.com`)**: Daily Google employee account added to the project with **Least-Privilege Developer Roles**.

---

### 0.1 Step 1: Create the Project as Super Admin (`admin@udaylunawat.altostrat.com`)

1. Open **[Google Cloud Console](https://console.cloud.google.com/)** logged in as **`admin@udaylunawat.altostrat.com`**.
2. Select Organization: **`udaylunawat.altostrat.com`**.
3. Click **NEW PROJECT**:
   * **Project Name**: `bestbuy-catalog-agent`
   * **Project ID**: `bestbuy-catalog-agent`
   * **Billing Account**: Select your `$2,000` Argolis Billing Account.
4. Click **CREATE**.
5. Note your **Project Number** (e.g. `16419621690`) from the project dashboard.

---

### 0.2 Step 2: Complete IAM Permissions Setup (Google "Secure-by-Default" Baseline)

Under Google's **Secure-by-Default IAM baseline**, both the **Developer User** and the **System Service Accounts** require explicit roles to build containers and deploy serverless workloads.

#### A. Required Developer Roles (`udaylunawat@gcp.altostrat.com`)
In Cloud Console under project `bestbuy-catalog-agent` $\to$ **IAM & Admin** $\to$ **IAM** $\to$ **Grant Access**:

| Role ID | Role Title | Purpose |
| :--- | :--- | :--- |
| `roles/run.admin` | Cloud Run Admin | Deploy, configure, and manage Cloud Run revisions |
| `roles/bigquery.admin` | BigQuery Administrator | Create dataset `catalog`, table `products`, and load data |
| `roles/storage.admin` | Storage Admin | Create and manage `run-sources-*` build buckets |
| `roles/artifactregistry.admin` | Artifact Registry Admin | Store and retrieve built container images |
| `roles/secretmanager.admin` | Secret Manager Admin | Store API keys (`GEMINI_API_KEY`) securely |
| `roles/iam.serviceAccountUser` | Service Account User | Authorize Cloud Run to run as the runtime service account |
| `roles/cloudbuild.builds.editor`| Cloud Build Editor | Submit container build and deployment jobs |
| `roles/serviceusage.serviceUsageConsumer` | Service Usage Consumer | Consume GCP APIs and quotas |
| `roles/monitoring.editor` | Monitoring Editor | Create and view Cloud Monitoring dashboards |

---

#### B. Required Service Account Roles (Build & Runtime Automation)
In Cloud Console $\to$ **IAM & Admin** $\to$ **IAM** $\to$ **Grant Access**:

| Principal (Service Account) | Role ID | Role Title | Purpose |
| :--- | :--- | :--- | :--- |
| `PROJECT_NUMBER-compute@developer.gserviceaccount.com`<br>*(e.g. `16419621690-compute@developer.gserviceaccount.com`)* | `roles/storage.objectViewer` | Storage Object Viewer | Required for Cloud Build worker to fetch source archive |
| `PROJECT_NUMBER-compute@developer.gserviceaccount.com` | `roles/cloudbuild.builds.builder` | Cloud Build Builder | Execute buildpacks and container compilation |
| `PROJECT_NUMBER-compute@developer.gserviceaccount.com` | `roles/logging.logWriter` | Logs Writer | Stream build logs to Cloud Logging |
| `PROJECT_NUMBER@cloudbuild.gserviceaccount.com`<br>*(if present)* | `roles/run.admin` | Cloud Run Admin | Deploy built container to Cloud Run |
| `PROJECT_NUMBER@cloudbuild.gserviceaccount.com`<br>*(if present)* | `roles/iam.serviceAccountUser` | Service Account User | Act as runtime service account |

---

### 0.3 One-Shot CLI Script for Super Admin (Alternative to Console UI)

If running as `admin@udaylunawat.altostrat.com` in Cloud Shell:

```bash
export PROJECT_ID="bestbuy-catalog-agent"
export PROJECT_NUMBER="$(gcloud projects describe $PROJECT_ID --format='value(projectNumber)')"
export DEVELOPER="udaylunawat@gcp.altostrat.com"

# 1. Grant Developer User Roles
for role in \
    roles/run.admin \
    roles/bigquery.admin \
    roles/storage.admin \
    roles/artifactregistry.admin \
    roles/secretmanager.admin \
    roles/iam.serviceAccountUser \
    roles/cloudbuild.builds.editor \
    roles/serviceusage.serviceUsageConsumer \
    roles/monitoring.editor; do
    gcloud projects add-iam-policy-binding "$PROJECT_ID" \
        --member="user:${DEVELOPER}" \
        --role="$role"
done

# 2. Grant Compute & Build Service Account Roles
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
    --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
    --role="roles/storage.objectViewer"

gcloud projects add-iam-policy-binding "$PROJECT_ID" \
    --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
    --role="roles/cloudbuild.builds.builder"

gcloud projects add-iam-policy-binding "$PROJECT_ID" \
    --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
    --role="roles/logging.logWriter"
```

---

### 0.4 Step 3: Configure Developer Terminal (`udaylunawat@gcp.altostrat.com`)

In your workstation terminal:

```bash
# 1. Ensure on argolis configuration
gcloud config configurations activate argolis

# 2. Point to project
export PROJECT_ID="bestbuy-catalog-agent"
export REGION="us-central1"
export ZONE="us-central1-a"

gcloud config set project $PROJECT_ID
gcloud config set compute/region $REGION
gcloud config set compute/zone $ZONE

# 3. Set Quota Project on Application Default Credentials
gcloud auth application-default set-quota-project $PROJECT_ID

echo "Connected to Project: $PROJECT_ID on user udaylunawat@gcp.altostrat.com"
```

---

## 🚀 Task 1: Bootstrap BigQuery & Application Secrets

Execute the automated, safe bootstrap script:

```bash
cd /usr/local/google/home/udaylunawat/Desktop/l300/capstone/project_5_ecommerce

./scripts/bootstrap_gcp.sh
```

What this script does:
1. Enables required Google Cloud APIs (`bigquery.googleapis.com`, `run.googleapis.com`, `cloudbuild.googleapis.com`, `secretmanager.googleapis.com`, `cloudtrace.googleapis.com`, `aiplatform.googleapis.com`).
2. Creates BigQuery dataset `catalog` in `us-central1`.
3. Creates table `catalog.products` using `data/schema.json`.
4. Ingests the Best Buy electronics dataset via `data/seed_data.py`.
5. Uploads `GEMINI_API_KEY` from `.env` to Google Secret Manager.

---

## 🏗️ Task 2: Deploy to Google Cloud Run

Execute the automated deployment pipeline:

```bash
./scripts/deploy.sh
```

Pipeline Steps:
1. **Pytest Coverage Gate**: Runs all 27 unit, integration, and SLA tests enforcing $\ge 80\%$ code coverage (achieving **85.43%**).
2. **Container Build & Deploy**: Builds the multi-stage Docker container via Google Cloud Buildpacks and deploys to **Google Cloud Run** in `us-central1`.
3. **Live Health Probe**: Probes `${SERVICE_URL}/healthz` to verify zero-downtime startup.
4. **Output Table**: Prints all interactive URLs (Web App, Swagger UI, A2A Agent Card, Cloud Console).

---

## 🧹 Task 3: Safe Rollback & Teardown

If you need to tear down sandbox resources:

```bash
./scripts/teardown_gcp.sh
```

Prompts for confirmation and cleanly removes Cloud Run services, BigQuery datasets, and Secret Manager keys.

---

## 🎯 Architecture Compliance Matrix

| Capability | Implementation | L300 Module Alignment |
| :--- | :--- | :--- |
| **Governance & IAM** | SMO `udaylunawat.altostrat.com` + Least-Privilege RBAC | Module 1: Security & IAM |
| **Data Warehouse** | BigQuery `catalog.products` with partitioned schema | Module 2: BigQuery & MCP |
| **Orchestration** | Google ADK with `gemini-3.5-flash` + Callback Caching | Module 3: Agent Development |
| **Telemetry** | OpenTelemetry SDK + Cloud Trace + Monitoring Dashboard | Module 4: Observability |
| **Quality Flywheel** | Human Feedback API (`/api/feedback`) + ADK Eval Manifest | Module 4: Quality Flywheel |
| **IaC & CI/CD** | 100% Terraform + Google Cloud Build (>80% cov gate) | Module 5: Deploying Agents |
| **Enterprise Fleet** | Gemini Enterprise A2A publishing & Agent Registry | Module 6: Enterprise Publishing |

---

## 7. How to Access the Live Web App in Your Browser (Resolving 403 Forbidden)

### Why 403 Forbidden Occurs by Default
In Argolis Self-Managed Organizations, the default organization policy **Domain Restricted Sharing** (`constraints/iam.allowedPolicyMemberDomains`) prevents granting public anonymous invoker (`allUsers`) permissions on Cloud Run.

### Solution 1: Instant Authenticated Proxy (Recommended for Developers)
You can open the live application locally while it runs 100% on Google Cloud Run by using the official `gcloud` proxy:

```bash
gcloud run services proxy bestbuy-catalog-agent \
    --project=bestbuy-catalog-agent \
    --region=us-central1 \
    --port=8080
```

Once running, navigate to:
* 🌐 **Web Comparison UI**: [http://localhost:8080](http://localhost:8080)
* 📑 **Interactive OpenAPI / Swagger**: [http://localhost:8080/docs](http://localhost:8080/docs)
* 🤖 **A2A Agent Card**: [http://localhost:8080/.well-known/agent-card.json](http://localhost:8080/.well-known/agent-card.json)

`gcloud` will automatically inject your authenticated session credentials into every request.

---

### Solution 2: Make Cloud Run Publicly Accessible via Org Admin
If you want the raw `https://*.run.app` URL to be accessible directly in any browser tab without proxying:

1. Sign into the Google Cloud Console with your **Super Admin** identity: `admin@udaylunawat.altostrat.com`.
2. Go to **IAM & Admin** $\to$ **[Organization Policies](https://console.cloud.google.com/iam-admin/orgpolicies?project=bestbuy-catalog-agent)**.
3. In the filter box, type **`Domain restricted sharing`** (`constraints/iam.allowedPolicyMemberDomains`).
4. Click on the policy name $\to$ Click **MANAGE POLICY** (or **EDIT**).
5. Choose **Override parent's policy**.
6. Under **Policy values**, select **Allow all** (or delete the enforcement rule) $\to$ Click **Save**.
7. In your terminal, run:
   ```bash
   gcloud run services add-iam-policy-binding bestbuy-catalog-agent \
       --member="allUsers" \
       --role="roles/run.invoker" \
       --project=bestbuy-catalog-agent \
       --region=us-central1
   ```
8. The service URL `https://bestbuy-catalog-agent-ga5in3utkq-uc.a.run.app` will now load directly in any public browser window.
