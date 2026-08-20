import pytest
from tests.evals.metrics import evaluate_exact_match, evaluate_schema_compliance

def test_evaluate_exact_match_perfect():
    instance = {
        "response": {"parts": [{"text": "Comparing Apple iPad Pro (SKU: TAB-APL-IPRO11-M4) at $999.00 vs Galaxy Tab (SKU: TAB-SAM-GTS9-128) at $799.00."}]},
        "reference": {"response": {"parts": [{"text": "Apple iPad Pro SKU: TAB-APL-IPRO11-M4 $999.00 vs Samsung Galaxy Tab S9 SKU: TAB-SAM-GTS9-128 $799.00."}]}}
    }
    result = evaluate_exact_match(instance)
    assert result["score"] == 1.0

def test_evaluate_exact_match_mismatch():
    instance = {
        "response": {"parts": [{"text": "Comparing Apple iPad Pro at $899.00 vs Galaxy Tab at $750.00."}]},
        "reference": {"response": {"parts": [{"text": "Apple iPad Pro $999.00 vs Samsung Galaxy Tab S9 $799.00."}]}}
    }
    result = evaluate_exact_match(instance)
    assert result["score"] == 0.0

def test_evaluate_schema_compliance_valid_table():
    md = """
| Specification | Apple iPad Pro 11 M4 | Samsung Galaxy Tab S9 |
| :--- | :--- | :--- |
| Price | $999.00 | $799.00 |
| Processor | Apple M4 | Snapdragon 8 Gen 2 |

### Key Differences
- Faster CPU on M4.

### Value Verdict
The iPad Pro offers higher performance.
"""
    instance = {"response": {"parts": [{"text": md}]}}
    result = evaluate_schema_compliance(instance)
    assert result["score"] == 1.0
