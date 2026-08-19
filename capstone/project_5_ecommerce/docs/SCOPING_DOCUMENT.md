
Project Scope
GenAI Co-Build Scope Agreement
Cloud AI FDE Team
Project Name
Best Buy Catalog Comparison Agent
Engagement Type
Onboarding Project 5 (eCommerce Domain)
Staging Environment
100% Self-Contained in Argolis Sandbox


Metadata
Customer Name: TechBuy Retailers (Simulated)
Agreement Date: June 13, 2026
Agreement Status: Draft
Customer Sponsor: [TechBuy VP of Digital Commerce]
Google Sponsor: GenAI FDE Manager (M1)
Customer Lead: [TechBuy Lead Cloud Architect]
Google Lead: FDE Pod Lead / Onboarding Buddy


Company Overview
TechBuy Retailers is a major consumer electronics retailer looking to modernize its online shopping experience. The company wants to deploy a conversational "Product Comparison Agent" that allows customers to compare detailed specifications and prices across thousands of catalog items. The platform must be provisioned entirely through Infrastructure as Code (IaC) and support automated serverless deployments to ensure ease of replication across regional sandboxes.


Project Overview
Best Buy Catalog Comparison Agent (AI Sandbox Initiative)
Lay the underlying foundation for e-commerce agentic capabilities by developing a secure, self-contained AI Catalog Operations Sandbox.

This engagement focuses on establishing a secure, scalable "AI Sandbox" inside the onboarding FDE's allocated Argolis Project. It empowers operators to deploy a comparison agent that queries a BigQuery product catalog via structured tool-calling. The project will bridge the gap between shoppers requesting complex natural language product comparisons and the engineering need for automated, codified infrastructure (Terraform) and serverless deployments (Cloud Run & Cloud Build).


Project Scope
Scope / Deliverable
Responsible Party
Design of the Agentic Architecture: ADK agent utilizing structured tool-calling to fetch and compare product attributes.
Google FDE (Noogler)
Data Engineering & Storage: Ingestion of Best Buy product catalog JSON/CSV dataset into Google BigQuery.
Google FDE (Noogler)
Infrastructure as Code (IaC): Provisioning of all GCP resources (Cloud Run, BigQuery, GCS, IAM, Service Accounts) via Terraform.
Google FDE (Noogler)
CI/CD Pipeline: Configuration of Google Cloud Build to execute formatting checks, run tests, build containers, and deploy to Cloud Run.
Google FDE (Noogler)
Observability Setup: OpenTelemetry and Cloud Trace integration to profile query processing latency.
Google FDE (Noogler)
Automated Verification: pytest suite with mocked BigQuery client and LLM tool calls, achieving >80% code coverage.
Google FDE (Noogler)
Out of Scope
Real-time inventory synchronization with live warehouse databases (static catalog only).
Processing of active customer checkout transactions or credit card inputs.
Deployments beyond the allocated, self-contained Argolis Sandbox environment.


User Journey
Submit Comparison Query: A customer inputs a natural language comparison query (e.g., "Compare the key specs and price differences between the iPad Pro 11-inch and the Samsung Galaxy Tab S9").
Intent & Entity Extraction: The CatalogAgent parses the query, extracts the target products (iPad Pro 11, Galaxy Tab S9) and comparison attributes (price, specs).
Structured Tool-Calling: The agent calls the query_catalog tool, passing the extracted parameters. The tool executes a SQL query on the BigQuery product catalog.
Data Retrieval & Analysis: The tool returns structured product specs and prices. The agent synthesizes this data, identifies key differences, and formats them.
Display Output: The frontend displays a structured comparison matrix (markdown table) along with a summary narrative and inline citations pointing to the catalog item IDs.
Infrastructure Deployment: A developer makes a code change, pushes to git, and Cloud Build automatically deploys the updated container to Cloud Run.


Objectives
Business Objectives
Increase Conversion Rates: Help shoppers make informed purchasing decisions faster by providing instant, side-by-side comparison tables.
Codify Operations: Enable the engineering team to spin up new isolated digital catalog sandboxes in minutes using Terraform.
Reduce Latency: Deflect manual catalog searches, returning comparison results in <3.0 seconds.
Technical Objectives
Structured Tool-Calling: Enforce strict tool usage where the model queries BigQuery rather than hallucinating product specifications.
Codified Deployments (IaC): Ensure 100% of required sandbox infrastructure is provisioned via Terraform HCL files.
Automated CI/CD: Implement a Google Cloud Build pipeline that handles unit testing and deployments on Git merges.


Timeline
Sprint
Phase
User Stories
Tasks & Owners
Sprint 1
Tactical (Discovery)
As a developer, I want to initialize my git repo, define my Terraform files, and prepare the BigQuery schema.
Initialize Repo, write baseline Terraform files, define BQ schema. (FDE Noogler)
Sprint 2
Tactical (Data Ingestion)
As an engineer, I want to build the data ingestion pipeline to load Best Buy JSON/CSV catalog files into BigQuery.
Write python ingestion scripts, execute initial BigQuery load. (FDE Noogler)
Sprint 3
Strategic (Orchestration)
As a developer, I want to build the ADK Catalog agent, configure BigQuery tool-calling, and design the React matrix UI.
Develop ADK agent, build SQL query tools, construct React UI. (FDE Noogler)
Sprint 4
Strategic (CI/CD & Evals)
As a developer, I want to write the Cloud Build configuration, configure OpenTelemetry, and write the pytest suite.
Write cloudbuild.yaml, configure OTEL, and write pytests. (FDE Noogler)
Sprint 5
Strategic (Deployment & IaC)
As an engineer, I want to execute the Terraform plan to provision sandbox resources and run the initial deploy.
Execute Terraform apply, verify deployment on Cloud Run. (FDE Noogler)
Sprint 6
Disengagement
As a builder, I want to run my Product Readiness Review (PRR) readout, sanitize my code, and transition assets.
Run PRR readout with Lead, upload clean code to FDE shared repository. (FDE Noogler)


Technical Requirements
Onboarding (Model A - In-Environment)
Provisioning occurs inside the FDE's allocated Argolis Project sandbox.
Access to development organizations and tools (GitHub, etc.).
Development completed using JetSki / AGY 2.0 with Gemini 3.5 Flash assistance.
Data Sources
Primary Corpus: Best Buy Product Catalog (curated JSON/CSV).
Storage: Loaded into Google BigQuery tables.
Data Policy: Public catalog data only. No customer data or PII.
Integration Points
BigQuery API: For executing SQL queries via Python DB-API or client library.
Google Cloud Build: For automated CI/CD pipelines.
Technology Requirements
Runtime: Python 3.11+ / FastAPI
Frontend: React 18+ / TypeScript / Tailwind CSS
Orchestration: Google ADK / AGY SDK
IaC: Terraform (Google Provider)
Models: Gemini 2.5 Pro (for reasoning and comparison synthesis), Gemini 3.5 Flash (for coding and evals)
Infrastructure: Google Cloud Run, BigQuery, Cloud Storage, Cloud Build, Secret Manager, VPC Service Controls, OpenTelemetry, Cloud Trace


Working Methodology and Environment Requirements
This project follows Model A: In-Environment Development.

Development Environment: Complete development staged inside the secure Argolis sandbox.
Tooling: Access to JetSki IDE and Gemini 3.5 Flash.
Infrastructure: Dedicated GCP Dev Project (fde-bestbuy-sandbox-dev) with BigQuery, Cloud Run, GCS, Cloud Build, and Secret Manager APIs active.
Identity/IAM: Enforced Least-Privilege IAM roles for the service accounts, codified in Terraform.
Data Policy: Public catalog data.


Team, Cadence, and Logistics
[NOTE: this section is here as context from a real scoping doc - since this is for solo project execution this does not need to be executed]
Manager (M1): General oversight, milestone gates, and PRR escalation.
Pod Lead / Buddy: Strategic advisor, code reviews, and PR approvals (50-70% technical contribution).
Core Builder (Noogler): Tactical owner of the end-to-end SDLC and final deliverable.
Daily Rhythm: 15-minute morning standup. Weekly status review and code walkthroughs.
Communication Channel: Shared Google Chat Space (fde-onboard-bestbuy-catalog).


Success Metrics & Transition Plan
Success Criteria (The "Definition of Done")
Functional Verification: Average score of 2-Competent across all FDE grading categories.
100% of product specifications in the final comparison matrix must match the BigQuery database values.
Zero code-generation logic or queries executed directly on external databases (all routed via BigQuery tool).
>=80% code coverage on FastAPI backend logic (mocking BigQuery).
Operational Verification: Infrastructure provisioned entirely via Terraform (terraform apply runs clean), application deployed via Cloud Build to Google Cloud Run.
Observability: Completed OpenTelemetry and Cloud Trace setup, exporting logs, BigQuery latencies, and tool execution times.
Transition Plan
Platform Extraction: Upon successful completion of Milestone 5, the Noogler enters the mandated 1-week Squad Cooldown.
Sanitation & Harvesting: The Noogler generalizes the Terraform modules, removes project-specific variables, and pushes the reusable components to the FDE central repository.
Asset Registration: The containerized mock environment and Terraform scripts are published to the Demo Library and transitioned to the demo operations team.
