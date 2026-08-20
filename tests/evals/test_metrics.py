import pytest
from tests.evals.metrics import (
    evaluate_exact_match,
    evaluate_schema_compliance,
    evaluate_spec_faithfulness,
    evaluate_attribute_coverage,
    evaluate_price_delta_precision,
    evaluate_trajectory_efficiency,
)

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

def test_evaluate_spec_faithfulness():
    instance = {
        "response": {"parts": [{"text": "Apple iPad Pro at $999.00 vs Samsung Galaxy Tab S9 at $799.99"}]},
        "context": [
            {"brand": "Apple", "model": "iPad Pro", "price": 999.00},
            {"brand": "Samsung", "model": "Galaxy Tab S9", "price": 799.99}
        ]
    }
    result = evaluate_spec_faithfulness(instance)
    assert result["score"] == 1.0

def test_evaluate_attribute_coverage():
    instance = {
        "response": {"parts": [{"text": "The price is $999. It features an M4 processor with an OLED display and 16GB RAM storage. Value verdict is excellent."}]}
    }
    result = evaluate_attribute_coverage(instance)
    assert result["score"] == 1.0

def test_evaluate_price_delta_precision_correct():
    instance = {
        "response": {"parts": [{"text": "Product A is $1000.00 and Product B is $800.00, representing a savings of $200.00."}]}
    }
    result = evaluate_price_delta_precision(instance)
    assert result["score"] == 1.0

def test_evaluate_price_delta_precision_incorrect():
    instance = {
        "response": {"parts": [{"text": "Product A is $1000.00 and Product B is $800.00, with a savings of $500.00."}]}
    }
    result = evaluate_price_delta_precision(instance)
    assert result["score"] == 0.0

def test_evaluate_trajectory_efficiency():
    instance = {
        "agent_data": {
            "turns": [
                {
                    "turn_index": 0,
                    "events": [
                        {"author": "agent", "content": {"parts": [{"function_call": {"name": "query_catalog", "args": {"query": "iPad"}}}]}}
                    ]
                }
            ]
        }
    }
    result = evaluate_trajectory_efficiency(instance)
    assert result["score"] == 1.0

