"""
tests/evals/metrics.py
Deterministic Python Code Execution Metrics for E-Commerce Evaluation.
Runs in microseconds with zero LLM inference costs and zero token overhead.
"""
import re
from typing import Any, Dict

def evaluate_exact_match(instance: Dict[str, Any]) -> Dict[str, Any]:
    """
    Verifies that all prices and SKUs in response text match golden reference / ground truth.
    Supports both 7-digit numeric SKUs and structured alphanumeric catalog SKUs.
    """
    response_text = ""
    if "response" in instance:
        resp = instance["response"]
        if isinstance(resp, dict):
            parts = resp.get("parts", [{}])
            response_text = parts[0].get("text", "") if parts else resp.get("text", "")
        elif isinstance(resp, str):
            response_text = resp

    reference_text = ""
    if "reference" in instance:
        ref = instance["reference"]
        if isinstance(ref, dict):
            parts = ref.get("response", {}).get("parts", [{}]) if "response" in ref else ref.get("parts", [{}])
            reference_text = parts[0].get("text", "") if parts else ref.get("text", "")
        elif isinstance(ref, str):
            reference_text = ref

    # Extract SKUs: 7-digit numbers or standard catalog SKU formats (e.g. TAB-APL-IPRO11-M4)
    sku_pattern = r"(?:[A-Z]{2,4}-[A-Z0-9]+-[A-Z0-9]+-[A-Z0-9]+|\b\d{7}\b)"
    gen_skus = set(re.findall(sku_pattern, response_text))
    ref_skus = set(re.findall(sku_pattern, reference_text))

    # Extract Prices ($XXX.XX or $X,XXX.XX or $XXX)
    price_pattern = r"\$\d{1,3}(?:,\d{3})*(?:\.\d{2})?"
    gen_prices = set(re.findall(price_pattern, response_text))
    ref_prices = set(re.findall(price_pattern, reference_text))

    sku_match = ref_skus.issubset(gen_skus) if ref_skus else True
    price_match = ref_prices.issubset(gen_prices) if ref_prices else True

    score = 1.0 if (sku_match and price_match) else 0.0
    explanation = f"SKU Match: {sku_match} (Found: {gen_skus}, Ref: {ref_skus}). Price Match: {price_match} (Found: {gen_prices}, Ref: {ref_prices})."

    return {"score": score, "explanation": explanation}


def evaluate_schema_compliance(instance: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validates that output contains a valid Markdown comparison table with key sections.
    """
    response_text = ""
    if "response" in instance:
        resp = instance["response"]
        if isinstance(resp, dict):
            parts = resp.get("parts", [{}])
            response_text = parts[0].get("text", "") if parts else resp.get("text", "")
        elif isinstance(resp, str):
            response_text = resp

    table_pattern = r"\|.+\|.+\|.+\|"
    header_matches = re.findall(table_pattern, response_text)

    has_table = len(header_matches) >= 3  # Header + separator + at least one data row
    has_takeaway = any(token in response_text for token in ["Key Differences", "Executive Takeaway", "Key Takeaways", "Differences", "Advantage"])
    has_value = any(token in response_text for token in ["Value Verdict", "Value Analysis", "Verdict", "Recommendation", "Verdict:"])

    passed = has_table and has_takeaway and has_value
    score = 1.0 if passed else 0.0
    explanation = f"Table Detected: {has_table} (rows={len(header_matches)}), Takeaway: {has_takeaway}, Value: {has_value}."

    return {"score": score, "explanation": explanation}
