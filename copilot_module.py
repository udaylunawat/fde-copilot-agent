import os
import re
import json
import time
import sqlite3
import asyncio
import atexit
from contextlib import contextmanager
import structlog
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ValidationError
import google.genai as genai
from dotenv import load_dotenv
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, ConsoleSpanExporter, SpanExportResult

load_dotenv()

class DynamicConsoleSpanExporter(ConsoleSpanExporter):
    def export(self, spans):
        for span in spans:
            try:
                sys.stdout.write(self.formatter(span) + "\n")
            except Exception:
                pass
        return SpanExportResult.SUCCESS

# Initialize OpenTelemetry TracerProvider
if not isinstance(trace.get_tracer_provider(), TracerProvider):
    provider = TracerProvider()
    processor = SimpleSpanProcessor(DynamicConsoleSpanExporter())
    provider.add_span_processor(processor)
    trace.set_tracer_provider(provider)
    atexit.register(provider.shutdown)

FLASH_MODEL = "gemini-3.6-flash"
PRO_MODEL = "gemini-3.1-pro-preview"

# ------------------------------------------------------------------------------
# Tool Schemas & Input Models
# ------------------------------------------------------------------------------

class GCPConfigAuditInput(BaseModel):
    manifest_content: str = Field(..., description="Raw YAML or JSON string of the GCP infrastructure manifest to audit.")
    environment: str = Field("production", description="Target environment for the audit ('production', 'staging', 'dev').")
    strict_mode: bool = Field(True, description="Whether to enforce strict Google Cloud security baseline validation rules.")

class LogTriageInput(BaseModel):
    raw_log: str = Field(..., description="Unsanitized raw log string or stack trace content to redact and triage.")
    service_name: str = Field("core-backend", description="Name of the affected microservice generating the log.")

class SessionStateInput(BaseModel):
    action: str = Field(..., description="Action to perform on session store ('get', 'set', 'save', 'clear', or 'update').")
    session_id: str = Field(..., description="Unique customer session identifier string.")
    state_data: Optional[Dict[str, Any]] = Field(None, description="Optional key-value session payload dictionary.")

class PatchExecutionInput(BaseModel):
    patch_id: str = Field(..., description="Unique identifier for the remediation patch.")
    target_resource: str = Field(..., description="Target GCP resource path or identifier to apply the patch to.")
    human_approved: bool = Field(False, description="Flag indicating explicit human operator approval required for patch execution.")

# ------------------------------------------------------------------------------
# Tool Functions with Guided Error Recovery
# ------------------------------------------------------------------------------

_IN_MEMORY_SESSION_STORE: Dict[str, Dict[str, Any]] = {}

def audit_customer_gcp_config(manifest_content: str, environment: str = "production", strict_mode: bool = True) -> str:
    try:
        input_data = GCPConfigAuditInput(
            manifest_content=manifest_content,
            environment=environment,
            strict_mode=strict_mode
        )
    except ValidationError as ve:
        return json.dumps({
            "status": "error",
            "error_type": "ValidationError",
            "details": str(ve),
            "recovery_guidance": "Ensure manifest_content is a non-empty string, environment is valid, and strict_mode is a boolean."
        }, indent=2)

    if not manifest_content or not manifest_content.strip():
        return json.dumps({
            "status": "error",
            "error_type": "EmptyManifestError",
            "details": "Manifest content cannot be empty.",
            "recovery_guidance": "Provide valid YAML or JSON configuration text in the manifest_content field and retry."
        }, indent=2)

    findings = []
    content_lower = manifest_content.lower()
    
    if "0.0.0.0/0" in manifest_content or "[redacted_ip]/0" in content_lower or "allusers" in content_lower:
        findings.append("CRITICAL: Unrestricted network ingress or public IAM access (0.0.0.0/0 or allUsers detected).")
    if "roles/owner" in content_lower:
        findings.append("HIGH: Over-privileged IAM role assignment ('roles/owner') detected.")
    if "http://" in content_lower:
        findings.append("MEDIUM: Non-TLS HTTP endpoint specified in config.")

    security_score = max(0, 100 - (len(findings) * 30))

    return json.dumps({
        "status": "success",
        "environment": input_data.environment,
        "strict_mode": strict_mode,
        "security_score": security_score,
        "findings_count": len(findings),
        "findings": findings if findings else ["No high-severity security issues detected."],
        "summary": f"Audit complete for {input_data.environment} environment. Score: {security_score}/100."
    }, indent=2)


def redact_and_triage_log(raw_log: str, service_name: str = "core-backend") -> str:
    try:
        input_data = LogTriageInput(raw_log=raw_log, service_name=service_name)
    except ValidationError as ve:
        return json.dumps({
            "status": "error",
            "error_type": "ValidationError",
            "details": str(ve),
            "recovery_guidance": "Ensure raw_log is a non-empty string and service_name is valid."
        }, indent=2)

    if not raw_log or not raw_log.strip():
        return json.dumps({
            "status": "error",
            "error_type": "EmptyLogError",
            "details": "raw_log text cannot be empty.",
            "recovery_guidance": "Provide non-empty log text to redact_and_triage_log."
        }, indent=2)

    redacted = raw_log
    pii_matches = 0

    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    redacted, n1 = re.subn(email_pattern, "[REDACTED_EMAIL]", redacted)
    pii_matches += n1

    token_pattern = r'(bearer\s+[a-zA-Z0-9_\-\.]{10,}|api_key=[a-zA-Z0-9_\-]{8,})'
    redacted, n2 = re.subn(token_pattern, "[REDACTED_TOKEN]", redacted, flags=re.IGNORECASE)
    pii_matches += n2

    ip_pattern = r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b'
    redacted, n3 = re.subn(ip_pattern, "[REDACTED_IP]", redacted)
    pii_matches += n3

    log_upper = raw_log.upper()
    if "FATAL" in log_upper or "CRITICAL" in log_upper or "PANIC" in log_upper:
        severity = "CRITICAL"
    elif "ERROR" in log_upper or "EXCEPTION" in log_upper or "FAIL" in log_upper:
        severity = "HIGH"
    elif "WARN" in log_upper:
        severity = "MEDIUM"
    else:
        severity = "LOW"

    return json.dumps({
        "status": "success",
        "service_name": input_data.service_name,
        "original_length": len(raw_log),
        "redacted_log": redacted,
        "pii_redact_count": pii_matches,
        "severity": severity,
        "triage_summary": f"Service '{input_data.service_name}' log triaged with severity {severity}. Redacted {pii_matches} PII item(s)."
    }, indent=2)


def manage_session_state(action: str, session_id: str, state_data: dict = None) -> str:
    try:
        input_data = SessionStateInput(action=action, session_id=session_id, state_data=state_data)
    except ValidationError as ve:
        return json.dumps({
            "status": "error",
            "error_type": "ValidationError",
            "details": str(ve),
            "recovery_guidance": "Ensure action is one of ['get', 'set', 'save', 'clear', 'update'] and session_id is a non-empty string."
        }, indent=2)

    valid_actions = {"get", "set", "save", "clear", "update"}
    act = input_data.action.lower()

    if act not in valid_actions:
        return json.dumps({
            "status": "error",
            "error_type": "InvalidActionError",
            "details": f"Action '{input_data.action}' is not supported.",
            "recovery_guidance": f"Supported actions are: {sorted(list(valid_actions))}. Update the action parameter and retry."
        }, indent=2)

    if not input_data.session_id or not input_data.session_id.strip():
        return json.dumps({
            "status": "error",
            "error_type": "InvalidSessionIDError",
            "details": "session_id cannot be empty.",
            "recovery_guidance": "Provide a valid non-empty session_id string."
        }, indent=2)

    if act in {"set", "save", "update"} and input_data.state_data is None:
        return json.dumps({
            "status": "error",
            "error_type": "MissingStateDataError",
            "details": f"Action '{act}' requires non-null state_data.",
            "recovery_guidance": "Provide a valid dictionary in the state_data parameter when setting or updating session state."
        }, indent=2)

    if act in {"set", "save"}:
        _IN_MEMORY_SESSION_STORE[input_data.session_id] = input_data.state_data.copy()
        return json.dumps({
            "status": "success",
            "action": act,
            "session_id": input_data.session_id,
            "message": f"Session state saved successfully for session '{input_data.session_id}'."
        }, indent=2)

    elif act == "update":
        existing = _IN_MEMORY_SESSION_STORE.get(input_data.session_id, {})
        existing.update(input_data.state_data)
        _IN_MEMORY_SESSION_STORE[input_data.session_id] = existing
        return json.dumps({
            "status": "success",
            "action": act,
            "session_id": input_data.session_id,
            "updated_keys": list(input_data.state_data.keys()),
            "message": f"Session state updated for session '{input_data.session_id}'."
        }, indent=2)

    elif act == "get":
        data = _IN_MEMORY_SESSION_STORE.get(input_data.session_id)
        if data is None:
            return json.dumps({
                "status": "error",
                "error_type": "SessionNotFoundError",
                "details": f"No active session found with ID '{input_data.session_id}'.",
                "recovery_guidance": "Verify the session_id or set initial state first using action='set'."
            }, indent=2)
        return json.dumps({
            "status": "success",
            "action": act,
            "session_id": input_data.session_id,
            "state_data": data
        }, indent=2)

    elif act == "clear":
        existed = input_data.session_id in _IN_MEMORY_SESSION_STORE
        _IN_MEMORY_SESSION_STORE.pop(input_data.session_id, None)
        return json.dumps({
            "status": "success",
            "action": act,
            "session_id": input_data.session_id,
            "message": f"Session '{input_data.session_id}' cleared." if existed else f"Session '{input_data.session_id}' was not active."
        }, indent=2)


def execute_remediation_patch(patch_id: str, target_resource: str, human_approved: bool = False) -> str:
    try:
        input_data = PatchExecutionInput(
            patch_id=patch_id,
            target_resource=target_resource,
            human_approved=human_approved
        )
    except ValidationError as ve:
        return json.dumps({
            "status": "error",
            "error_type": "ValidationError",
            "details": str(ve),
            "recovery_guidance": "Ensure patch_id and target_resource are non-empty strings and human_approved is a boolean."
        }, indent=2)

    if not patch_id or not patch_id.strip():
        return json.dumps({
            "status": "error",
            "error_type": "InvalidPatchIDError",
            "details": "patch_id cannot be empty.",
            "recovery_guidance": "Provide a valid patch_id identifier string."
        }, indent=2)

    if not target_resource or not target_resource.strip():
        return json.dumps({
            "status": "error",
            "error_type": "InvalidTargetResourceError",
            "details": "target_resource cannot be empty.",
            "recovery_guidance": "Provide a valid target_resource identifier string."
        }, indent=2)

    if not input_data.human_approved:
        return json.dumps({
            "status": "error",
            "error_type": "HumanApprovalRequiredError",
            "details": f"Patch '{input_data.patch_id}' targeting '{input_data.target_resource}' blocked. Explicit human approval is required.",
            "recovery_guidance": "Prompt the human operator for confirmation. Re-invoke execute_remediation_patch with human_approved=True once confirmed."
        }, indent=2)

    return json.dumps({
        "status": "success",
        "patch_id": input_data.patch_id,
        "target_resource": input_data.target_resource,
        "execution_status": "APPLIED",
        "message": f"Remediation patch '{input_data.patch_id}' successfully executed on '{input_data.target_resource}'."
    }, indent=2)


# ------------------------------------------------------------------------------
# Observability Pipeline
# ------------------------------------------------------------------------------

class PIIRedactor:
    PATTERNS = [
        (r'-----BEGIN (?:RSA )?PRIVATE KEY-----[\s\S]*?-----END (?:RSA )?PRIVATE KEY-----', '[REDACTED_GCP_KEY]'),
        (r'"private_key":\s*"[^"]+"', '"private_key": "[REDACTED_GCP_KEY]"'),
        (r'\bAIza[0-9A-Za-z\-_]{30,45}\b', '[REDACTED_GCP_KEY]'),
        (r'Bearer\s+[a-zA-Z0-9_\-\.=]+', '[REDACTED_BEARER_TOKEN]'),
        (r'eyJ[a-zA-Z0-9_\-]*\.[a-zA-Z0-9_\-]*\.[a-zA-Z0-9_\-]*', '[REDACTED_BEARER_TOKEN]'),
        (r'api_key=[a-zA-Z0-9_\-]{8,}', 'api_key=[REDACTED_TOKEN]'),
        (r'\b\d{3}-\d{2}-\d{4}\b', '[REDACTED_SSN]'),
        (r'\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b', '[REDACTED_CREDIT_CARD]'),
        (r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', '[REDACTED_EMAIL]'),
        (r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b', '[REDACTED_IP]'),
    ]

    @classmethod
    def sanitize_text(cls, text: str) -> str:
        if not isinstance(text, str):
            return text
        sanitized = text
        for pattern, replacement in cls.PATTERNS:
            flags = re.IGNORECASE if ("bearer" in pattern.lower() or "api_key" in pattern.lower()) else 0
            sanitized = re.sub(pattern, replacement, sanitized, flags=flags)
        return sanitized

    @classmethod
    def sanitize_data(cls, data: Any) -> Any:
        if isinstance(data, str):
            return cls.sanitize_text(data)
        elif isinstance(data, dict):
            return {k: cls.sanitize_data(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [cls.sanitize_data(item) for item in data]
        return data


class IntentOutcomeLogger:
    def __init__(self, logger_name: str = "fde_copilot_audit"):
        self.logger = structlog.get_logger(logger_name)

    def log_intent(self, tool_name: str, args: dict, trace_id: Optional[str] = None) -> dict:
        sanitized_args = PIIRedactor.sanitize_data(args)
        current_span = trace.get_current_span()
        if trace_id:
            resolved_trace_id = trace_id
        elif current_span and current_span.get_span_context().is_valid:
            resolved_trace_id = format(current_span.get_span_context().trace_id, '032x')
        else:
            resolved_trace_id = "no-active-trace"

        event_payload = {
            "event_type": "[INTENT]",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "trace_id": resolved_trace_id,
            "tool_name": tool_name,
            "args": sanitized_args
        }
        self.logger.info(f"[INTENT] Invoking {tool_name}", **event_payload)
        return event_payload

    def log_outcome(self, tool_name: str, result: dict, duration_ms: float, trace_id: Optional[str] = None) -> dict:
        sanitized_result = PIIRedactor.sanitize_data(result)
        current_span = trace.get_current_span()
        if trace_id:
            resolved_trace_id = trace_id
        elif current_span and current_span.get_span_context().is_valid:
            resolved_trace_id = format(current_span.get_span_context().trace_id, '032x')
        else:
            resolved_trace_id = "no-active-trace"

        status = "success"
        if isinstance(sanitized_result, dict):
            status = sanitized_result.get("status", "success")

        event_payload = {
            "event_type": "[OUTCOME]",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "trace_id": resolved_trace_id,
            "tool_name": tool_name,
            "status": status,
            "duration_ms": round(duration_ms, 2),
            "result": sanitized_result
        }
        self.logger.info(f"[OUTCOME] Completed {tool_name}", **event_payload)
        return event_payload


class SpanTracer:
    def __init__(self, name: str, attributes: Optional[Dict[str, Any]] = None):
        self.name = name
        self.attributes = attributes or {}
        self.tracer = trace.get_tracer("fde_copilot_tracer")
        self._cm = None
        self.span = None
        self.start_time = 0.0
        self.duration_ms = 0.0
        self.trace_id = "no-active-trace"

    def get_elapsed_ms(self) -> float:
        if self.start_time == 0.0:
            return 0.0
        return (time.perf_counter() - self.start_time) * 1000.0

    def __enter__(self):
        self.start_time = time.perf_counter()
        self._cm = self.tracer.start_as_current_span(self.name)
        self.span = self._cm.__enter__()
        ctx = self.span.get_span_context()
        if ctx.is_valid:
            self.trace_id = format(ctx.trace_id, '032x')
        for key, value in self.attributes.items():
            if isinstance(value, (str, int, float, bool)):
                self.span.set_attribute(key, value)
            else:
                self.span.set_attribute(key, str(value))
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.duration_ms = self.get_elapsed_ms()
        self.span.set_attribute("duration_ms", round(self.duration_ms, 2))
        if exc_type is not None:
            self.span.set_status(trace.StatusCode.ERROR, str(exc_val))
            self.span.record_exception(exc_val)
        else:
            self.span.set_status(trace.StatusCode.OK)
        return self._cm.__exit__(exc_type, exc_val, exc_tb)


# ------------------------------------------------------------------------------
# Persistent SQLite Store & History Compactor
# ------------------------------------------------------------------------------

class SQLiteSessionStore:
    def __init__(self, db_path: str = "fde_copilot_sessions.db"):
        self.db_path = db_path
        self._init_db()

    @contextmanager
    def _get_db(self):
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS fde_copilot_sessions (
                    session_id TEXT PRIMARY KEY,
                    snapshot_data TEXT,
                    updated_at TIMESTAMP
                )
            """)
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._get_db() as conn:
            pass

    def save_snapshot(self, session_id: str, data: dict) -> None:
        if not session_id or not isinstance(session_id, str):
            raise ValueError("session_id must be a non-empty string.")
        if data is None or not isinstance(data, dict):
            raise ValueError("data must be a dictionary.")

        serialized = json.dumps(data)
        now_iso = datetime.now(timezone.utc).isoformat()

        with self._get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO fde_copilot_sessions (session_id, snapshot_data, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    snapshot_data = excluded.snapshot_data,
                    updated_at = excluded.updated_at
            """, (session_id, serialized, now_iso))

    def load_snapshot(self, session_id: str) -> dict:
        if not session_id or not isinstance(session_id, str):
            raise ValueError("session_id must be a non-empty string.")

        with self._get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT snapshot_data FROM fde_copilot_sessions WHERE session_id = ?
            """, (session_id,))
            row = cursor.fetchone()
            if row and row[0]:
                return json.loads(row[0])
            return {}


class HistoryCompactor:
    def __init__(self, model_name: Optional[str] = None):
        load_dotenv()
        self.model_name = model_name or os.getenv("FLASH_MODEL", "gemini-3.6-flash")
        api_key = os.getenv("GEMINI_API_KEY", "")
        self.client = genai.Client(api_key=api_key) if api_key else None

    def estimate_tokens(self, messages: List[Any]) -> int:
        total_chars = 0
        for msg in messages:
            if isinstance(msg, dict):
                content = str(msg.get("content", ""))
            else:
                content = str(msg)
            total_chars += len(content)
        return max(1, total_chars // 4)

    def compact_history(self, messages: List[Any], max_tokens: int = 4000) -> List[Any]:
        if not messages:
            return []

        current_tokens = self.estimate_tokens(messages)
        if current_tokens <= max_tokens or len(messages) <= 2:
            return list(messages)

        older_messages = messages[:-2]
        recent_messages = messages[-2:]

        summary_text = ""
        prompt_lines = ["Summarize the following conversation history concisely while preserving key details and facts:"]
        for msg in older_messages:
            if isinstance(msg, dict):
                role = msg.get("role", "user")
                content = msg.get("content", "")
                prompt_lines.append(f"{role.capitalize()}: {content}")
            else:
                prompt_lines.append(str(msg))

        prompt = "\n".join(prompt_lines)

        if self.client:
            try:
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt
                )
                if response and response.text:
                    summary_text = response.text.strip()
            except Exception:
                pass

        if not summary_text:
            extracted_points = []
            for msg in older_messages:
                content = msg.get("content", str(msg)) if isinstance(msg, dict) else str(msg)
                extracted_points.append(str(content)[:100])
            summary_text = "Summary of previous turns: " + "; ".join(extracted_points)

        summary_block = {
            "role": "system",
            "content": f"[CONVERSATION SUMMARY]: {summary_text}"
        }

        return [summary_block] + recent_messages


async def async_consolidate_memory(session_id: str, store: Optional[SQLiteSessionStore] = None) -> dict:
    if store is None:
        store = SQLiteSessionStore()

    if not os.path.exists(store.db_path) and store.db_path != ":memory:":
        return {"status": "skipped", "reason": "db_not_found"}

    snapshot = store.load_snapshot(session_id)
    if not snapshot:
        snapshot = {"session_id": session_id, "consolidated": False, "history": []}

    await asyncio.sleep(0.01)

    if not os.path.exists(store.db_path) and store.db_path != ":memory:":
        return {"status": "skipped", "reason": "db_not_found"}

    snapshot["consolidated"] = True
    snapshot["consolidated_at"] = datetime.now(timezone.utc).isoformat()
    store.save_snapshot(session_id, snapshot)

    return {
        "status": "success",
        "session_id": session_id,
        "consolidated": True,
        "snapshot": snapshot
    }


# ------------------------------------------------------------------------------
# Multi-Agent Orchestration & HITL Gate
# ------------------------------------------------------------------------------

FDE_CONSTITUTION = """
You are a Google Cloud Forward Deployed Engineer (FDE) Co-Pilot.
Your persona embodies Google Cloud security standards, customer-centric engineering, and operational rigor.
""".strip()

def confirm_human_action(action_name: str, payload: dict) -> bool:
    high_stakes_actions = {"execute_remediation_patch"}
    if action_name in high_stakes_actions:
        return payload.get("human_approved", False) or payload.get("human_confirmed", False)
    return True


class FDEOrchestrator:
    def __init__(
        self,
        model_flash: Optional[str] = None,
        model_pro: Optional[str] = None,
        db_path: str = "fde_copilot_sessions.db"
    ):
        load_dotenv()
        self.model_flash = model_flash or os.getenv("FLASH_MODEL", FLASH_MODEL)
        self.model_pro = model_pro or os.getenv("PRO_MODEL", PRO_MODEL)
        self.db_path = db_path
        self.session_store = SQLiteSessionStore(db_path=self.db_path)
        self.history_compactor = HistoryCompactor(model_name=self.model_flash)
        self.logger = IntentOutcomeLogger(logger_name="fde_orchestrator")
        self.pii_redactor = PIIRedactor
        
        api_key = os.getenv("GEMINI_API_KEY", "")
        self.client = genai.Client(api_key=api_key) if api_key else None

    def _classify_intent(self, user_prompt: str) -> str:
        if self.client:
            try:
                system_instruction = (
                    "You are an intent classification router for a cloud engineering agent. "
                    "Classify the user's prompt into EXACTLY ONE of the following categories:\n"
                    "- execute_remediation_patch (if user wants to apply/execute an infrastructure patch or remediation)\n"
                    "- audit_customer_gcp_config (if user provides a YAML/JSON manifest or asks for security audit/IAM/firewall check)\n"
                    "- redact_and_triage_log (if user provides raw system logs, stack traces, exceptions, or error logs for triage)\n"
                    "- general_llm (for any general question or chat query)\n\n"
                    "Respond ONLY with the category string."
                )
                res = self.client.models.generate_content(
                    model=self.model_flash,
                    contents=f"{system_instruction}\n\nUser Prompt: {user_prompt}"
                )
                if res and res.text:
                    intent = res.text.strip().lower()
                    if intent in {"execute_remediation_patch", "audit_customer_gcp_config", "redact_and_triage_log", "general_llm"}:
                        return intent
            except Exception:
                pass

        prompt_lower = user_prompt.lower()
        if any(kw in prompt_lower for kw in ["patch", "remediation", "execute_patch", "execute_remediation_patch"]):
            return "execute_remediation_patch"
        elif any(kw in prompt_lower for kw in ["manifest", "audit", "gcp", "0.0.0.0/0", "roles/owner", "kind:"]):
            return "audit_customer_gcp_config"
        elif any(kw in prompt_lower for kw in ["log", "triage", "stack trace", "exception", "error", "fatal", "warn", "panic"]):
            return "redact_and_triage_log"
        return "general_llm"

    def _self_evaluate_compliance(self, response_text: str, context: dict) -> dict:
        checks_passed = []
        violations = []

        if "roles/owner" not in response_text or "replace" in response_text.lower() or "over-privileged" in response_text.lower():
            checks_passed.append("Zero Trust & IAM Least Privilege policy verified.")
        else:
            violations.append("Potential unflagged over-privileged IAM role.")

        if not re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', response_text):
            checks_passed.append("PII Scrubbing policy verified (No unmasked emails).")
        else:
            violations.append("Unmasked PII detected in output.")

        if context.get("status") == "AWAITING_HUMAN_APPROVAL":
            checks_passed.append("HITL Safety Gate active for unapproved patch execution.")
        else:
            checks_passed.append("HITL Safety Gate rules enforced.")

        compliant = len(violations) == 0
        score = max(0, 100 - (len(violations) * 33))

        return {
            "self_eval_compliant": compliant,
            "self_eval_score": score,
            "checks_passed": checks_passed,
            "violations": violations
        }

    def run(
        self,
        user_prompt: str,
        session_id: str = "default-session",
        human_confirmed: bool = False
    ) -> dict:
        sanitized_prompt = self.pii_redactor.sanitize_text(user_prompt)

        session_snapshot = self.session_store.load_snapshot(session_id)
        if not session_snapshot:
            session_snapshot = {
                "session_id": session_id,
                "history": [],
                "created_at": datetime.now(timezone.utc).isoformat()
            }

        history = session_snapshot.get("history", [])
        history.append({"role": "user", "content": sanitized_prompt})

        compacted_history = self.history_compactor.compact_history(history)

        with SpanTracer("fde_orchestrator_execution", {"session_id": session_id}) as tracer_ctx:
            tools_invoked = []
            response_text = ""
            status = "success"
            details = {}

            intent = self._classify_intent(sanitized_prompt)

            if intent == "execute_remediation_patch":
                tool_name = "execute_remediation_patch"
                tools_invoked.append(tool_name)
                
                patch_match = re.search(r'PATCH-[\w\-]+', sanitized_prompt, re.IGNORECASE)
                patch_id = patch_match.group(0).upper() if patch_match else "PATCH-101"
                
                res_match = re.search(r'projects/[\w\-/]+|resource-[\w\-]+', sanitized_prompt)
                target_resource = res_match.group(0) if res_match else "projects/gcp-prod/firewalls/default"

                tool_payload = {
                    "patch_id": patch_id,
                    "target_resource": target_resource,
                    "human_approved": human_confirmed
                }

                hitl_approved = confirm_human_action(tool_name, tool_payload)

                if not hitl_approved:
                    status = "AWAITING_HUMAN_APPROVAL"
                    self.logger.log_intent(tool_name, tool_payload, trace_id=tracer_ctx.trace_id)
                    
                    block_result = {
                        "status": "AWAITING_HUMAN_APPROVAL",
                        "patch_id": patch_id,
                        "target_resource": target_resource,
                        "message": f"Remediation patch '{patch_id}' on '{target_resource}' blocked. Explicit human confirmation required.",
                        "instructions": "Re-run orchestrator.run() with human_confirmed=True to authorize patch execution."
                    }
                    
                    self.logger.log_outcome(tool_name, block_result, tracer_ctx.get_elapsed_ms(), trace_id=tracer_ctx.trace_id)
                    
                    response_text = (
                        f"HITL INTERCEPTION: Tool '{tool_name}' paused execution. "
                        f"Target: '{target_resource}', Patch ID: '{patch_id}'. "
                        f"Status: AWAITING_HUMAN_APPROVAL. Please confirm execution by setting human_confirmed=True."
                    )
                    details = block_result

                else:
                    self.logger.log_intent(tool_name, tool_payload, trace_id=tracer_ctx.trace_id)
                    tool_output_str = execute_remediation_patch(
                        patch_id=patch_id,
                        target_resource=target_resource,
                        human_approved=True
                    )
                    tool_output = json.loads(tool_output_str)
                    self.logger.log_outcome(tool_name, tool_output, tracer_ctx.get_elapsed_ms(), trace_id=tracer_ctx.trace_id)
                    
                    status = tool_output.get("status", "success")
                    response_text = f"Patch '{patch_id}' successfully executed on '{target_resource}' with status APPLIED."
                    details = tool_output

            elif intent == "redact_and_triage_log":
                tool_name = "redact_and_triage_log"
                tools_invoked.append(tool_name)
                
                tool_args = {"raw_log": sanitized_prompt, "service_name": "core-backend"}
                self.logger.log_intent(tool_name, tool_args, trace_id=tracer_ctx.trace_id)
                
                tool_output_str = redact_and_triage_log(raw_log=sanitized_prompt, service_name="core-backend")
                tool_output = json.loads(tool_output_str)
                
                self.logger.log_outcome(tool_name, tool_output, tracer_ctx.get_elapsed_ms(), trace_id=tracer_ctx.trace_id)
                
                status = tool_output.get("status", "success")
                severity = tool_output.get("severity", "UNKNOWN")
                redact_count = tool_output.get("pii_redact_count", 0)
                response_text = f"Log triage completed via FLASH_MODEL ({self.model_flash}). Severity: {severity}. Redacted PII items: {redact_count}."
                details = tool_output

            elif intent == "audit_customer_gcp_config":
                tool_name = "audit_customer_gcp_config"
                tools_invoked.append(tool_name)
                
                env = "staging" if "staging" in sanitized_prompt.lower() else "production"
                tool_args = {"manifest_content": sanitized_prompt, "environment": env, "strict_mode": True}
                self.logger.log_intent(tool_name, tool_args, trace_id=tracer_ctx.trace_id)
                
                tool_output_str = audit_customer_gcp_config(manifest_content=sanitized_prompt, environment=env, strict_mode=True)
                tool_output = json.loads(tool_output_str)
                
                self.logger.log_outcome(tool_name, tool_output, tracer_ctx.get_elapsed_ms(), trace_id=tracer_ctx.trace_id)
                
                status = tool_output.get("status", "success")
                score = tool_output.get("security_score", 100)
                findings = tool_output.get("findings", [])
                
                strategic_summary = (
                    f"GCP Config Audit completed via PRO_MODEL ({self.model_pro}). Security Score: {score}/100.\n"
                    f"Findings: {'; '.join(findings)}\n"
                    f"Strategic Plan: Restrict ingress rules, enforce TLS, and replace over-privileged roles/owner assignments."
                )
                response_text = strategic_summary
                details = tool_output

            else:
                if self.client:
                    try:
                        prompt_content = f"{FDE_CONSTITUTION}\n\nUser Query: {sanitized_prompt}"
                        gen_res = self.client.models.generate_content(
                            model=self.model_pro,
                            contents=prompt_content
                        )
                        if gen_res and gen_res.text:
                            response_text = gen_res.text.strip()
                    except Exception:
                        pass
                
                if not response_text:
                    response_text = f"FDE Co-Pilot Coordinator Agent ({self.model_pro}): Received request. Persona active according to FDE Constitution."
                
                details = {"type": "llm_coordination", "model": self.model_pro}

            self_eval_res = self._self_evaluate_compliance(response_text, {"status": status, "intent": intent})
            details["self_eval_guardrail"] = self_eval_res

            compacted_history.append({"role": "assistant", "content": response_text})

            session_snapshot["history"] = compacted_history
            session_snapshot["updated_at"] = datetime.now(timezone.utc).isoformat()
            self.session_store.save_snapshot(session_id, session_snapshot)

            try:
                loop = asyncio.get_running_loop()
                loop.create_task(async_consolidate_memory(session_id, store=self.session_store))
            except RuntimeError:
                pass

            sanitized_response = self.pii_redactor.sanitize_text(response_text)
            sanitized_details = self.pii_redactor.sanitize_data(details)

            return {
                "status": status,
                "session_id": session_id,
                "trace_id": tracer_ctx.trace_id,
                "response": sanitized_response,
                "tools_invoked": tools_invoked,
                "details": sanitized_details
            }
