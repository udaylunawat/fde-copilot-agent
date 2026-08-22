import os


def test_vpc_gateway_terraform_structure():
    tf_path = os.path.join(os.path.dirname(__file__), "..", "deployment", "terraform", "vpc_gateway.tf")
    assert os.path.exists(tf_path), "deployment/terraform/vpc_gateway.tf must exist"
    with open(tf_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "google_network_services_agent_gateway" in content, "vpc_gateway.tf must declare google_network_services_agent_gateway"
    assert "AGENT_TO_ANYWHERE" in content, "Agent Gateway must be in AGENT_TO_ANYWHERE mode"
    assert "google_compute_network_attachment" in content, "vpc_gateway.tf must declare google_compute_network_attachment for PSC"
    assert "time_sleep" in content or "wait_gateway_stabilization" in content, "vpc_gateway.tf must include stabilization time_sleep buffer"
    assert "google_network_services_gateway_security_policy" in content, "vpc_gateway.tf must bind Model Armor security policy"

def test_iam_least_privilege_roles():
    tf_path = os.path.join(os.path.dirname(__file__), "..", "deployment", "terraform", "iam.tf")
    assert os.path.exists(tf_path), "deployment/terraform/iam.tf must exist"
    with open(tf_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "roles/bigquery.jobUser" in content
    assert "roles/bigquery.dataViewer" in content
    assert "roles/aiplatform.user" in content
    assert "roles/cloudtrace.agent" in content
    assert "roles/logging.logWriter" in content
    assert "roles/run.invoker" in content, "iam.tf must declare roles/run.invoker for Discovery Engine A2A"
    assert "roles/run.admin" in content, "iam.tf must declare roles/run.admin for Cloud Build"
    assert "roles/iam.serviceAccountUser" in content, "iam.tf must declare roles/iam.serviceAccountUser"
    assert "roles/discoveryengine.editor" in content, "iam.tf must declare roles/discoveryengine.editor"
