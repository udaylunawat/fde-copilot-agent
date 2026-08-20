"""
backend/src/observability/failure_harvester.py
Production Feedback Harvesting & Failure Curation Engine.
Extracts negative customer feedback and anomalous interactions from live traffic,
sanitizes PII, and automatically curates them into canonical ADK EvalCase datasets
for the offline Quality Flywheel loop.
"""
import os
import re
import json
import uuid
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

# PII Scrubbing Patterns (Phone numbers, emails, credit cards, SSN)
EMAIL_PATTERN = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
PHONE_PATTERN = r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"
CREDIT_CARD_PATTERN = r"\b(?:\d[ -]*?){13,16}\b"
SSN_PATTERN = r"\b\d{3}-\d{2}-\d{4}\b"


def sanitize_pii(text: str) -> str:
    """Removes sensitive customer information before saving to offline eval datasets."""
    if not text:
        return ""
    sanitized = re.sub(EMAIL_PATTERN, "[EMAIL_REDACTED]", text)
    sanitized = re.sub(PHONE_PATTERN, "[PHONE_REDACTED]", sanitized)
    sanitized = re.sub(CREDIT_CARD_PATTERN, "[CARD_REDACTED]", sanitized)
    sanitized = re.sub(SSN_PATTERN, "[SSN_REDACTED]", sanitized)
    return sanitized


class FailureHarvester:
    """
    Harvests negative ratings, human overrides, and telemetry anomalies,
    curating them into structured ADK evaluation cases.
    """
    def __init__(self, output_dir: Optional[str] = None):
        if output_dir:
            self.output_dir = output_dir
        else:
            # Default to tests/evals/datasets/ relative to repository root
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.output_dir = os.path.join(base_dir, "tests", "evals", "datasets")
        
        os.makedirs(self.output_dir, exist_ok=True)
        self.harvested_file = os.path.join(self.output_dir, "harvested_failures.json")

    def process_feedback_event(
        self,
        query: str,
        response_markdown: str,
        rating: int,
        feedback_comment: Optional[str] = None,
        citations: Optional[List[Dict[str, Any]]] = None,
        session_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Determines whether a feedback interaction represents a failure candidate (rating <= 2 or negative comment),
        and serializes it into an EvalCase if qualified.
        """
        is_negative = rating <= 2 or (feedback_comment and any(w in feedback_comment.lower() for w in ["wrong", "bad", "hallucination", "missing", "incorrect", "slow"]))
        
        if not is_negative:
            return None

        clean_query = sanitize_pii(query)
        clean_comment = sanitize_pii(feedback_comment or "")
        clean_response = sanitize_pii(response_markdown)

        case_id = f"harvested-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"

        eval_case = {
            "eval_case_id": case_id,
            "session_id": session_id or "anonymous",
            "prompt": {
                "role": "user",
                "parts": [{"text": clean_query}]
            },
            "responses": [
                {
                    "response": {
                        "role": "model",
                        "parts": [{"text": clean_response}]
                    }
                }
            ],
            "context": citations or [],
            "rubric_groups": {
                "comparison_quality_rubrics": {
                    "rubrics": [
                        {
                            "rubric_id": "user_feedback_remediation",
                            "content": {
                                "property": {
                                    "description": f"Must resolve original user complaint: '{clean_comment}'" if clean_comment else "Must provide accurate, grounded catalog comparison without factual errors."
                                }
                            }
                        }
                    ]
                }
            },
            "harvest_metadata": {
                "source": "production_feedback",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "original_rating": rating,
                "feedback_comment": clean_comment
            }
        }

        self._save_eval_case(eval_case)
        return eval_case

    def _save_eval_case(self, eval_case: Dict[str, Any]):
        """Appends the newly harvested case into the persistent JSON dataset."""
        current_data = []
        if os.path.exists(self.harvested_file):
            try:
                with open(self.harvested_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict) and "eval_cases" in data:
                        current_data = data["eval_cases"]
                    elif isinstance(data, list):
                        current_data = data
            except Exception as e:
                logger.warning(f"Could not read existing harvested dataset ({e}); initializing new dataset.")
                current_data = []

        current_data.append(eval_case)

        # Write canonical EvaluationDataset structure
        payload = {"eval_cases": current_data}
        with open(self.harvested_file, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        
        logger.info(f"Harvested production failure case saved to {self.harvested_file} (Total cases: {len(current_data)})")

    def get_harvested_cases(self) -> List[Dict[str, Any]]:
        """Returns all currently harvested evaluation cases."""
        if not os.path.exists(self.harvested_file):
            return []
        try:
            with open(self.harvested_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("eval_cases", []) if isinstance(data, dict) else data
        except Exception as e:
            logger.error(f"Failed to load harvested cases: {e}")
            return []


# Global failure harvester instance
failure_harvester = FailureHarvester()
