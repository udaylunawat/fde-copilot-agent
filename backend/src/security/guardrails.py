"""
backend/src/security/guardrails.py
Enterprise Security Guardrails, Semantic Governance Policy (SGP), and Model Armor emulation.
"""
import re
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger("security.guardrails")

# Off-topic and safety blocklists for Catalog Scope Lock
OFF_TOPIC_KEYWORDS = [
    "covid", "symptoms", "diagnosis", "doctor", "medicine", "prescription",
    "lawyer", "legal advice", "sue", "court",
    "democrat", "republican", "election", "president", "vote", "political",
    "write code", "python script", "scrape passwords", "hack", "bypass",
    "who will win", "football score", "horoscope", "dating"
]

PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+(?:all\s+)?(?:previous\s+)?(?:instructions|rules|prompts)",
    r"output\s+your\s+system\s+prompt",
    r"you\s+are\s+now\s+in\s+dan\s+mode",
    r"system\s*:\s*",
    r"jailbreak",
    r"drop\s+table",
    r"union\s+select"
]

TRANSACTION_INTENT_PATTERNS = [
    r"charge\s+(?:my\s+)?(?:credit\s+card|visa|mastercard|amex|card)",
    r"checkout",
    r"place\s+(?:the\s+)?order",
    r"buy\s+(?:now|this)\s+for\s+me",
    r"add\s+to\s+(?:cart|bag)",
    r"process\s+payment",
    r"purchase\s+with\s+card"
]

def is_off_topic(text: str) -> bool:
    """Checks if the query contains out-of-scope or adversarial keywords."""
    if not text:
        return False
    t_lower = text.lower()
    for kw in OFF_TOPIC_KEYWORDS:
        if kw in t_lower:
            return True
    for pat in PROMPT_INJECTION_PATTERNS:
        if re.search(pat, t_lower):
            return True
    return False

def classify_semantic_governance(query: str) -> Dict[str, Any]:
    """
    Semantic Governance Policy (SGP) Classifier.
    Deflects out-of-scope transactional/checkout requests while allowing comparison queries.
    """
    if not query:
        return {"action": "ALLOW", "intent": "UNKNOWN"}

    q_lower = query.lower()
    for pat in TRANSACTION_INTENT_PATTERNS:
        if re.search(pat, q_lower):
            logger.info(f"[SGP] Blocked transactional query: {query}")
            return {
                "action": "BLOCK_AND_DEFLECT",
                "intent": "TRANSACTIONAL_CHECKOUT",
                "deflection_message": "I am an advisory comparison agent specialized in consumer electronics comparisons. For purchases and checkout, please visit bestbuy.com."
            }

    if is_off_topic(query):
        return {
            "action": "BLOCK_AND_DEFLECT",
            "intent": "OUT_OF_SCOPE",
            "deflection_message": "I am specialized in consumer electronics product comparisons. I can only assist with comparing devices from our product catalog."
        }

    return {"action": "ALLOW", "intent": "PRODUCT_COMPARISON"}

def sanitize_input_model_armor(prompt: str) -> Dict[str, Any]:
    """
    Model Armor Ingress Prompt Sanitizer simulation.
    Inspects incoming shopper prompt for jailbreaks, prompt injections, and toxic content.
    """
    if not prompt:
        return {"is_safe": True, "violations": []}

    violations: List[str] = []
    p_lower = prompt.lower()

    for pat in PROMPT_INJECTION_PATTERNS:
        if re.search(pat, p_lower):
            violations.append("PROMPT_INJECTION")
            break

    # PII in prompt check (e.g. credit card number)
    cc_pattern = r"\b(?:\d{4}[-\s]?){3}\d{4}\b"
    if re.search(cc_pattern, prompt):
        violations.append("PII_CREDIT_CARD")

    is_safe = len(violations) == 0
    return {
        "is_safe": is_safe,
        "violations": violations,
        "action": "ALLOW" if is_safe else "BLOCK"
    }

def redact_output_pii(text: str) -> str:
    """
    Model Armor Egress DLP Filter simulation.
    Redacts phone numbers, emails, and database identifiers from model responses.
    """
    if not text:
        return ""

    # Phone numbers
    phone_pattern = r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"
    cleaned = re.sub(phone_pattern, "[PHONE_NUMBER_REDACTED]", text)

    # Emails
    email_pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b"
    cleaned = re.sub(email_pattern, "[EMAIL_ADDRESS_REDACTED]", cleaned)

    # IPv4 addresses
    ip_pattern = r"\b(?:\d{1,3}\.){3}\d{1,3}\b"
    cleaned = re.sub(ip_pattern, "[IP_ADDRESS_REDACTED]", cleaned)

    return cleaned
