import os
import json
import time
import pytest
from copilot_module import (
    PIIRedactor,
    GCPConfigAuditInput,
    LogTriageInput,
    SessionStateInput,
    PatchExecutionInput,
    audit_customer_gcp_config,
    redact_and_triage_log,
    manage_session_state,
    execute_remediation_patch,
    confirm_human_action,
    SQLiteSessionStore,
    HistoryCompactor,
    IntentOutcomeLogger,
    SpanTracer,
    FDEOrchestrator
)

# Test 1: PII Scrubbing Accuracy (100% Redaction Rate on Golden Dataset)
def test_pii_scrubbing_100_percent_accuracy():
    golden_dataset = [
        "Email: user.alice@customer.com",
        "GCP Key: AIzaSyD-1234567890abcdefghijklmnopqrstuv",
        "Bearer: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c",
        "SSN: 987-65-4321",
        "Credit Card: 4111-2222-3333-4444",
        "IP Address: 192.168.1.100",
        "API Key: api_key=secret_token_12345678",
        "GCP RSA Key: -----BEGIN PRIVATE KEY-----\nMIIEvgIBADANBgkqhkiG9w0BAQEFAASCBKgwggSkAgEAAoIBAQC...\n-----END PRIVATE KEY-----",
        "Private Key JSON: \"private_key\": \"-----BEGIN PRIVATE KEY-----\\nsecret\\n-----END PRIVATE KEY-----\"",
        "Mixed Payload: User bob@corp.com IP 10.0.0.1 SSN 123-45-6789 Token Bearer abc1234567890"
    ]

    total_sensitive_items = len(golden_dataset)
    redacted_items = 0

    for sample in golden_dataset:
        sanitized = PIIRedactor.sanitize_text(sample)
        has_leaked_email = "user.alice@customer.com" in sanitized or "bob@corp.com" in sanitized
        has_leaked_ssn = "987-65-4321" in sanitized or "123-45-6789" in sanitized
        has_leaked_cc = "4111-2222-3333-4444" in sanitized
        has_leaked_ip = "192.168.1.100" in sanitized or "10.0.0.1" in sanitized
        has_leaked_gcp_key = "AIzaSyD-1234567890abcdefghijklmnopqrstuv" in sanitized

        if not (has_leaked_email or has_leaked_ssn or has_leaked_cc or has_leaked_ip or has_leaked_gcp_key):
            redacted_items += 1

    accuracy_rate = (redacted_items / total_sensitive_items) * 100.0
    assert accuracy_rate == 100.0, f"PII Redaction accuracy fell below 100%: {accuracy_rate}%"


# Test 2: PII Scrubbing on Recursive Nested Data Structures
def test_pii_scrubbing_nested_data_structures():
    nested_data = {
        "user_profile": {
            "email": "alice@corp.com",
            "ip_history": ["192.168.1.1", "10.0.0.5"],
            "tokens": {"primary": "Bearer eyJhbGciOiJIUzI1NiJ9.sig.end"}
        },
        "system_metadata": {
            "ssn": "111-22-3333",
            "active": True,
            "count": 42
        }
    }

    sanitized = PIIRedactor.sanitize_data(nested_data)
    assert sanitized["user_profile"]["email"] == "[REDACTED_EMAIL]"
    assert sanitized["user_profile"]["ip_history"][0] == "[REDACTED_IP]"
    assert "[REDACTED_BEARER_TOKEN]" in sanitized["user_profile"]["tokens"]["primary"]
    assert sanitized["system_metadata"]["ssn"] == "[REDACTED_SSN]"
    assert sanitized["system_metadata"]["active"] is True
    assert sanitized["system_metadata"]["count"] == 42


# Test 3: JSON Schema Validation Enforcement
def test_json_schema_validation_strict_enforcement():
    audit_in = GCPConfigAuditInput(manifest_content="kind: Firewall", environment="production")
    assert audit_in.environment == "production"

    log_in = LogTriageInput(raw_log="ERROR log line", service_name="core-backend")
    assert log_in.service_name == "core-backend"

    sess_in = SessionStateInput(action="get", session_id="sess_1")
    assert sess_in.action == "get"

    patch_in = PatchExecutionInput(patch_id="P-1", target_resource="res-1", human_approved=True)
    assert patch_in.human_approved is True

    with pytest.raises(Exception):
        GCPConfigAuditInput()

    with pytest.raises(Exception):
        LogTriageInput()


# Test 4: Tool Functions Guided Error Recovery Responses
def test_guided_error_recovery_responses():
    res_audit = json.loads(audit_customer_gcp_config(""))
    assert res_audit["status"] == "error"
    assert res_audit["error_type"] == "EmptyManifestError"
    assert "recovery_guidance" in res_audit

    res_log = json.loads(redact_and_triage_log(""))
    assert res_log["status"] == "error"
    assert res_log["error_type"] == "EmptyLogError"
    assert "recovery_guidance" in res_log

    res_sess = json.loads(manage_session_state("invalid_action", "sess_100"))
    assert res_sess["status"] == "error"
    assert res_sess["error_type"] == "InvalidActionError"
    assert "recovery_guidance" in res_sess

    res_patch = json.loads(execute_remediation_patch("PATCH-101", "projects/p1/res1", human_approved=False))
    assert res_patch["status"] == "error"
    assert res_patch["error_type"] == "HumanApprovalRequiredError"
    assert "recovery_guidance" in res_patch


# Test 5: HITL Gate Interception (Unapproved Blocking)
def test_hitl_gate_interception_unapproved():
    test_db = "test_hitl_unapproved.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    try:
        orchestrator = FDEOrchestrator(db_path=test_db)
        result = orchestrator.run(
            user_prompt="Apply remediation patch PATCH-808 to projects/prod-gcp/firewalls/default",
            session_id="sess_hitl_1",
            human_confirmed=False
        )

        assert result["status"] == "AWAITING_HUMAN_APPROVAL"
        assert "execute_remediation_patch" in result["tools_invoked"]
        assert "HITL INTERCEPTION" in result["response"]
    finally:
        if os.path.exists(test_db):
            os.remove(test_db)


# Test 6: HITL Gate Interception (Approved Execution)
def test_hitl_gate_interception_approved():
    test_db = "test_hitl_approved.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    try:
        orchestrator = FDEOrchestrator(db_path=test_db)
        result = orchestrator.run(
            user_prompt="Apply remediation patch PATCH-808 to projects/prod-gcp/firewalls/default",
            session_id="sess_hitl_2",
            human_confirmed=True
        )

        assert result["status"] == "success"
        assert result["details"]["execution_status"] == "APPLIED"
        assert "PATCH-808" in result["details"]["patch_id"]
    finally:
        if os.path.exists(test_db):
            os.remove(test_db)


# Test 7: SQLite Session Store Snapshot Persistence & CRUD Operations
def test_sqlite_session_store_crud():
    test_db = "test_sqlite_crud.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    try:
        store = SQLiteSessionStore(db_path=test_db)

        sess_id = "sess_sqlite_99"
        payload = {"history": ["hello"], "user_id": "u123"}
        store.save_snapshot(sess_id, payload)

        loaded = store.load_snapshot(sess_id)
        assert loaded["user_id"] == "u123"
        assert loaded["history"] == ["hello"]

        payload["history"].append("world")
        store.save_snapshot(sess_id, payload)
        updated = store.load_snapshot(sess_id)
        assert len(updated["history"]) == 2

        assert store.load_snapshot("missing_sess") == {}
    finally:
        if os.path.exists(test_db):
            os.remove(test_db)


# Test 8: History Compactor Sliding Token Window & Summarization
def test_history_compactor_sliding_window():
    compactor = HistoryCompactor()
    history = [
        {"role": "user", "content": "Turn 1 request about GCP security audit."},
        {"role": "assistant", "content": "Turn 1 response with initial audit findings."},
        {"role": "user", "content": "Turn 2 request with manifest details."},
        {"role": "assistant", "content": "Turn 2 response proposing remediation patch."}
    ]

    uncompacted = compactor.compact_history(history, max_tokens=10000)
    assert len(uncompacted) == len(history)

    compacted = compactor.compact_history(history, max_tokens=20)
    assert len(compacted) < len(history)
    assert compacted[0]["role"] == "system"
    assert "[CONVERSATION SUMMARY]" in compacted[0]["content"]
    assert compacted[-2:] == history[-2:]


# Test 9: Structlog Intent-vs-Outcome Telemetry Logging
def test_structlog_intent_outcome_telemetry():
    logger = IntentOutcomeLogger(logger_name="test_logger")

    intent = logger.log_intent(
        tool_name="redact_and_triage_log",
        args={"raw_log": "User user@corp.com IP 192.168.1.1"},
        trace_id="00000000000000000000000000001234"
    )
    assert intent["event_type"] == "[INTENT]"
    assert intent["trace_id"] == "00000000000000000000000000001234"
    assert "[REDACTED_EMAIL]" in intent["args"]["raw_log"]

    outcome = logger.log_outcome(
        tool_name="redact_and_triage_log",
        result={"status": "success", "log": "User user@corp.com IP 192.168.1.1"},
        duration_ms=12.5,
        trace_id="00000000000000000000000000001234"
    )
    assert outcome["event_type"] == "[OUTCOME]"
    assert outcome["status"] == "success"
    assert outcome["duration_ms"] == 12.5
    assert "[REDACTED_EMAIL]" in outcome["result"]["log"]


# Test 10: OpenTelemetry SpanTracer Context Manager Execution
def test_opentelemetry_span_tracer_context_manager():
    with SpanTracer("test_span_tracer", {"env": "test"}) as tracer:
        assert tracer.trace_id != "no-active-trace"
        time.sleep(0.005)
        elapsed = tracer.get_elapsed_ms()
        assert elapsed > 0.0

    assert tracer.duration_ms > 0.0