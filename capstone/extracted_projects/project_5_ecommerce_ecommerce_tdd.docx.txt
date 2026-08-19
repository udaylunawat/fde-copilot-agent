
Technical Design Document
FDE Technical Design Document
Project Name: Best Buy Catalog Comparison Agent
FDE Lead(s): Google Cloud FDE Team (buddy/manager review)Last Updated: June 13, 2026Status: Under Review


Executive Summary
TechBuy Retailers requires a natural language product comparison agent to help customers analyze electronics specifications and prices. The agent must pull data directly from a BigQuery catalog via structured tool-calling to ensure accuracy, and the entire deployment must be automated using Terraform and Google Cloud Build.

This Technical Design Document outlines the architecture for the Best Buy Catalog Comparison Agent, an agentic system that:

Uses Structured Tool-Calling against BigQuery: Prevents product specification hallucinations by querying a structured BigQuery catalog.
Codifies Infrastructure (IaC): Provisions all GCP sandbox resources (BigQuery, Cloud Run, GCS, IAM perimeters) via Terraform.
Automates CI/CD: Automatically builds, tests, and deploys the application using Google Cloud Build.
Core "North Star" Metrics
Data Accuracy: 100% agreement between the specs generated in the comparison matrix and the actual values in the BigQuery tables.
IaC Deployment Success: 100% automated provisioning via Terraform without manual GCP console overrides.
CI/CD Execution Time: Total Cloud Build pipeline duration <= 5 minutes from git push to Cloud Run deployment.
Query Latency: p95 latency <= 3.0 seconds for generating a complete comparison report.


System Architecture
High-Level Diagram
graph TD
    User([Shopper]) -->|1. Submit Query| FE[React Frontend - TypeScript/Vite]
    FE -->|2. Asynchronous API Request| BE[FastAPI Backend - Cloud Run]
    
    subgraph Backend [FastAPI Backend - Secure Sandbox]
        BE -->|3. Forward Request| OR[ADK Root Agent]
        OR -->|4. Parse Entities & Call Tool| TQ[query_catalog Tool]
        TQ -->|5. Execute SQL Query| BQ[(Google BigQuery)]
        BQ -->|6. Return Spec JSON| TQ
        TQ -->|7. Return Structured Data| OR
        OR -->|8. Synthesize Comparison Matrix| GEM[Gemini 2.5 Pro]
        GEM -->|9. Return Markdown Report| OR
    end
    
    subgraph DevOps [CI/CD & IaC Infrastructure]
        Git[Git Repo] -->|Push to Main| CB[Google Cloud Build]
        CB -->|Run Tests| PY[Pytest Runner]
        CB -->|Build & Push Container| AR[Artifact Registry]
        CB -->|Execute IaC| TF[Terraform Runner]
        TF -->|Provision Resources| GCP[GCP Project Services]
        CB -->|Deploy App| BE
    end
    
    BE -->|10. Export Spans/Traces| OTEL[OpenTelemetry / Cloud Trace]
    BE -->|11. Stream Logs/Metrics| BQ_Tele[BigQuery Telemetry Sink]
Architecture Principles
Declarative Infrastructure: No GCP resources are created manually. Everything from IAM roles to BigQuery tables is codified in Terraform.
Accuracy via Tool-Calling: The generative model is not allowed to recall product facts from its weights. It must use structured data fetched by the database query tool.
Serverless Portability: The backend is hosted on Cloud Run, ensuring a zero-idle-cost development environment inside the Argolis Sandbox.


Technical Components & Agent Logic
1. Catalog Agent (ADK)
Logic: Receives natural language queries, extracts the entities (products and attributes), and invokes the query tool.
Prompt Instructions:

System Instructions:
You are a Product Expert. Your task is to compare the products requested by the user.
You must use the 'query_catalog' tool to fetch the specifications. Do not guess or use your own memory.
Format the output as a Markdown comparison table showing the attributes.
Provide a short narrative summarizing the key differences (value for money, performance highlights).
2. query_catalog Tool (ADK)
Logic: Intercepts the parameters (product names and attributes) and executes a parameterized SQL query against BigQuery.
Code Example (Simplified):

from google.cloud import bigquery
from pydantic import BaseModel, Field

class CatalogQueryInput(BaseModel):
    products: list[str] = Field(description="List of product names to search")
    attributes: list[str] = Field(description="Attributes to compare, e.g. price, cpu, memory")

def query_catalog(params: CatalogQueryInput) -> dict:
    client = bigquery.Client()
    # Execute parameterized query:
    query = """
        SELECT name, price, shortDescription, specifications 
        FROM `fde-bestbuy-sandbox-dev.catalog.products`
        WHERE name LIKE ANY (UNNEST(@product_names))
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ArrayQueryParameter("product_names", "STRING", [f"%{p}%" for p in params.products])
        ]
    )
    query_job = client.query(query, job_config=job_config)
    results = query_job.result()
    return [dict(row) for row in results]


Tooling & External Integrations
Database Schema (BigQuery)
Dataset: catalog
Table: products
sku: STRING (Primary Key)
name: STRING
price: FLOAT64
shortDescription: STRING
longDescription: STRING
specifications: JSON (Stores variable attributes like CPU, RAM, Battery Life dynamically)
Infrastructure as Code (Terraform)
File Structure:
deployment/terraform/providers.tf — Configures GCP and Google Beta providers.
deployment/terraform/variables.tf — Sets sandbox Project ID and region variables.
deployment/terraform/bigquery.tf — Defines BigQuery datasets, tables, and ingestion buckets.
deployment/terraform/cloudrun.tf — Configures Google Cloud Run service and Artifact Registry.
deployment/terraform/iam.tf — Sets up least-privilege service accounts and GCP IAM bindings.


Infrastructure, Security, & IAM
Staging Environment
Dev Project ID: fde-bestbuy-sandbox-dev
Region: us-central1
User Authentication & Authorization (IAM)
BigQuery Access: The backend's custom Service Account (catalog-agent-sa@fde-bestbuy-sandbox-dev.iam.gserviceaccount.com) is granted:
roles/bigquery.jobUser (to run queries).
roles/bigquery.dataViewer (on the catalog dataset).
Terraform execution SA: Cloud Build uses a high-privilege builder SA with rights to create Cloud Run services and BQ tables, strictly scoped inside the Sandbox perimeter.
VPC Service Controls (VPC-SC)
The Sandbox project is locked inside a VPC-SC perimeter, preventing BigQuery data exfiltration.


CI/CD Pipeline (Cloud Build)
File: deployment/cloudbuild.yaml
Build Steps:
Linting: Runs ruff check on the Python codebase.
Testing: Runs pytest with mock BigQuery client connections to achieve >80% coverage.
Docker Build: Builds the backend image.
Artifact Push: Pushes the image to Artifact Registry.
Terraform Apply: Applies the Terraform configuration, deploying the Artifact Registry image to Cloud Run.

steps:
  # 1. Run unit tests
  - name: 'python:3.11-slim'
    entrypoint: 'bash'
    args:
      - '-c'
      - |
        pip install -r backend/requirements.txt pytest pytest-cov ruff
        ruff check backend/src/
        pytest backend/ --cov=backend/src --cov-fail-under=80

  # 2. Build backend container
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'us-central1-docker.pkg.dev/$PROJECT_ID/catalog-repo/agent-image:latest', '-f', 'deployment/Dockerfile', '.']

  # 3. Push container image
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'us-central1-docker.pkg.dev/$PROJECT_ID/catalog-repo/agent-image:latest']

  # 4. Terraform Apply & Deploy
  - name: 'hashicorp/terraform:latest'
    entrypoint: 'sh'
    args:
      - '-c'
      - |
        cd deployment/terraform
        terraform init
        terraform apply -auto-approve -var="project_id=$PROJECT_ID"


Testing & Evaluation Framework
1. Heuristic Spec Check
Test: test_heuristic_spec_accuracy
Logic: Mocks the BigQuery client to return a known dataset for two products. Sends query to agent. Parses output table and asserts the prices and CPUs in the Markdown table match the mocked BigQuery values exactly.
2. Deployment Integration Test
Test: Verifies that the Terraform configuration validates successfully (terraform validate and terraform plan checks are integrated in the pre-commit hook).
3. Semantic Comparison Quality Evaluation
Test: test_comparison_faithfulness
Logic: Nightly runs check 80 comparison pairs. Uses Gemini 3.5 Flash to verify that the comparison summary accurately reflects the differences listed in the data tables.


Analytics, Insights & Feedback
User Behavior & Engagement
User Actions: Logs product comparison requests, copy markdown actions, and thumbs-up/down feedback. Stored in Firestore.
Session Metrics: Tracks number of comparisons run per session.
Operational & Business Intelligence
Usage & Cost: Logs token consumption per comparison and BigQuery query bytes scanned to monitor database cost.
Performance Trends: Captures BigQuery query execution latency vs. total agent reasoning latency.
BI Dashboards: Looker dashboards visualizing most compared product categories, database latencies, and average token costs.
Observability & Audit
Logging: Structured JSON logs including SQL query parameters are sent to Cloud Logging.
Audit Trails: Cloud Audit Logs track all changes to Terraform-provisioned infrastructure, IAM modifications, and database data access.
