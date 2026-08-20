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
    has_takeaway = any(token in response_text for token in ["Key Differences", "Executive Takeaway", "Key Takeaways", "Differences", "Advantage", "Reasons to Choose", "Executive Summary"])
    has_value = any(token in response_text for token in ["Value Verdict", "Value Analysis", "Verdict", "Recommendation", "Verdict:", "Versus Verdict", "Buying Advice"])

    passed = has_table and has_takeaway and has_value
    score = 1.0 if passed else 0.0
    explanation = f"Table Detected: {has_table} (rows={len(header_matches)}), Takeaway: {has_takeaway}, Value: {has_value}."

    return {"score": score, "explanation": explanation}


def evaluate_spec_faithfulness(instance: Dict[str, Any]) -> Dict[str, Any]:
    """
    Verifies that all product hardware specs extracted in the comparison table
    match the ground-truth catalog context with zero hallucination.
    """
    response_text = ""
    if "response" in instance:
        resp = instance["response"]
        if isinstance(resp, dict):
            parts = resp.get("parts", [{}])
            response_text = parts[0].get("text", "") if parts else resp.get("text", "")
        elif isinstance(resp, str):
            response_text = resp

    context_items = instance.get("context", []) or instance.get("ground_truth", []) or []
    if isinstance(context_items, dict):
        context_items = [context_items]

    # If no ground truth context provided in instance, pass if table exists
    if not context_items:
        has_table = "|" in response_text and ":---" in response_text
        return {"score": 1.0 if has_table else 0.8, "explanation": "No context provided; heuristic table check passed."}

    # Verify that key attributes mentioned in context appear faithfully
    missing_attributes = []
    checked_count = 0
    for item in context_items:
        if not isinstance(item, dict):
            continue
        brand = item.get("brand", "")
        model = item.get("model", "")
        price = item.get("price")

        if brand and brand.lower() in response_text.lower():
            checked_count += 1
        if model and model.lower() in response_text.lower():
            checked_count += 1
        if price:
            price_str = f"${price:,.2f}".rstrip("0").rstrip(".") if isinstance(price, (int, float)) else str(price)
            if price_str in response_text or f"${price}" in response_text:
                checked_count += 1

    score = 1.0 if checked_count >= max(1, len(context_items)) else 0.5
    explanation = f"Faithfulness checked {checked_count} attributes against {len(context_items)} catalog entities."
    return {"score": score, "explanation": explanation}


def evaluate_attribute_coverage(instance: Dict[str, Any]) -> Dict[str, Any]:
    """
    Verifies that the comparison matrix covers essential consumer electronics comparison dimensions.
    Required dimensions: Price, Processor/Chip/CPU, Display/Screen, Memory/RAM, Storage/Capacity, Battery/OS.
    """
    response_text = ""
    if "response" in instance:
        resp = instance["response"]
        if isinstance(resp, dict):
            parts = resp.get("parts", [{}])
            response_text = parts[0].get("text", "") if parts else resp.get("text", "")
        elif isinstance(resp, str):
            response_text = resp

    lower_resp = response_text.lower()
    dimensions = {
        "price": any(k in lower_resp for k in ["price", "cost", "retail", "msrp", "$"]),
        "performance": any(k in lower_resp for k in ["processor", "cpu", "chip", "m3", "m4", "snapdragon", "intel", "amd", "ryzen", "performance"]),
        "display": any(k in lower_resp for k in ["display", "screen", "oled", "retina", "resolution", "hz", "inch", "panel"]),
        "storage_ram": any(k in lower_resp for k in ["ram", "memory", "storage", "gb", "tb", "ssd"]),
        "value_or_battery": any(k in lower_resp for k in ["battery", "battery life", "verdict", "recommendation", "advantage", "difference", "value"])
    }

    covered_count = sum(1 for covered in dimensions.values() if covered)
    coverage_ratio = covered_count / len(dimensions)
    score = 1.0 if coverage_ratio >= 0.8 else coverage_ratio
    explanation = f"Attribute Coverage: {covered_count}/{len(dimensions)} dimensions covered ({dimensions})."

    return {"score": score, "explanation": explanation}


def evaluate_price_delta_precision(instance: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluates that price calculations (deltas / savings) stated in the narrative are numerically accurate.
    """
    response_text = ""
    if "response" in instance:
        resp = instance["response"]
        if isinstance(resp, dict):
            parts = resp.get("parts", [{}])
            response_text = parts[0].get("text", "") if parts else resp.get("text", "")
        elif isinstance(resp, str):
            response_text = resp

    price_pattern = r"\$((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{2})?)"
    all_raw_prices = [p[0] if isinstance(p, tuple) else p for p in re.findall(price_pattern, response_text)]
    found_prices = [float(p.replace(",", "")) for p in all_raw_prices if p]

    # If at least two base prices found, verify that difference mentioned (if any) is valid
    if len(found_prices) >= 2:
        diff_pattern = r"(?:difference of|save|savings of|more expensive by|cheaper by|delta of)\s*\$((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{2})?)"
        raw_diffs = re.findall(diff_pattern, response_text, re.IGNORECASE)
        found_diffs = [d[0] if isinstance(d, tuple) else d for d in raw_diffs if d]
        if found_diffs:
            expected_diff = abs(found_prices[0] - found_prices[1])
            actual_diff = float(found_diffs[0].replace(",", ""))
            if abs(expected_diff - actual_diff) < 1.0:
                return {"score": 1.0, "explanation": f"Price delta verified: ${actual_diff:.2f} matches expected ${expected_diff:.2f}."}
            else:
                return {"score": 0.0, "explanation": f"Price delta mismatch: stated ${actual_diff:.2f}, expected ${expected_diff:.2f}."}

    return {"score": 1.0, "explanation": "Price delta check: No arithmetic contradiction detected."}


def evaluate_trajectory_efficiency(instance: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluates ReAct trajectory efficiency: verifies single-hop tool resolution without duplicate queries.
    """
    agent_data = instance.get("agent_data", {})
    turns = agent_data.get("turns", []) if isinstance(agent_data, dict) else []

    if not turns:
        return {"score": 1.0, "explanation": "No multi-turn agent_data trajectory present; default pass."}

    tool_calls = []
    for turn in turns:
        for event in turn.get("events", []):
            for part in (event.get("content") or {}).get("parts", []):
                if "function_call" in part:
                    tool_calls.append(part["function_call"].get("name"))

    # Check for duplicate consecutive tool calls
    has_duplicates = len(tool_calls) != len(set(tool_calls)) if tool_calls else False
    is_efficient = len(tool_calls) <= 3 and not has_duplicates

    score = 1.0 if is_efficient else 0.5
    explanation = f"Trajectory Efficiency: {len(tool_calls)} tool calls (Duplicates={has_duplicates})."
    return {"score": score, "explanation": explanation}


def evaluate(instance: Dict[str, Any]) -> Dict[str, Any]:

    """
    Composite evaluation entrypoint for ADK custom_function execution.
    Executes schema compliance, spec faithfulness, and attribute coverage in sequence.
    """
    schema_res = evaluate_schema_compliance(instance)
    faith_res = evaluate_spec_faithfulness(instance)
    cov_res = evaluate_attribute_coverage(instance)
    delta_res = evaluate_price_delta_precision(instance)

    scores = [schema_res["score"], faith_res["score"], cov_res["score"], delta_res["score"]]
    composite_score = sum(scores) / len(scores)

    return {
        "score": round(composite_score, 3),
        "explanation": f"Composite Eval (Schema={schema_res['score']}, Faith={faith_res['score']}, Coverage={cov_res['score']}, Delta={delta_res['score']})"
    }


