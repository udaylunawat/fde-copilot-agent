"""
Unit tests for the Versus Comparison Engine (TDD Seam 1 & 2).
Verifies database grounding, autocomplete, Versus score calculations, 
advantage bullet extraction, and categorized comparative spec bars.
"""
import pytest
from backend.src.tools.catalog_tool import query_catalog
from backend.src.agent.versus_engine import (
    get_autocomplete_suggestions,
    calculate_versus_scores,
    extract_reasons_to_choose,
    build_spec_categories,
    generate_versus_comparison
)
from backend.src.models.schemas import ChatResponse, SpecCategoryGroup

@pytest.fixture
def sample_pair():
    prods = query_catalog(products=["iPad Pro", "Galaxy Tab"], max_results=2, include_descriptions=True)
    assert len(prods) >= 2
    return prods[0], prods[1]

def test_autocomplete_suggestions():
    """Verify autocomplete retrieves matching items from database."""
    suggestions = get_autocomplete_suggestions("iPad", limit=5)
    assert len(suggestions) > 0
    assert any("iPad" in s["name"] for s in suggestions)
    assert "sku" in suggestions[0]
    assert "price" in suggestions[0]

def test_calculate_versus_scores(sample_pair):
    """Verify Versus scoring produces 0-100 normalized scores with valid breakdowns."""
    prod_a, prod_b = sample_pair
    score_a, score_b, breakdown_a, breakdown_b = calculate_versus_scores(prod_a, prod_b)
    
    assert 0 <= score_a <= 100
    assert 0 <= score_b <= 100
    assert breakdown_a.total_score == score_a
    assert breakdown_b.total_score == score_b
    assert breakdown_a.display_score > 0
    assert breakdown_a.performance_score > 0

def test_extract_reasons_to_choose(sample_pair):
    """Verify quantitative advantage extraction ('+ [reason]')."""
    prod_a, prod_b = sample_pair
    reasons_a, reasons_b = extract_reasons_to_choose(prod_a, prod_b)
    
    assert len(reasons_a) >= 2
    assert len(reasons_b) >= 2
    assert all(r.startswith("+") or "faster" in r.lower() or "cheaper" in r.lower() or "display" in r.lower() or "battery" in r.lower() or "oled" in r.lower() for r in reasons_a + reasons_b)

def test_build_spec_categories(sample_pair):
    """Verify categorized specs with visual bar metrics."""
    prod_a, prod_b = sample_pair
    categories = build_spec_categories(prod_a, prod_b)
    
    assert len(categories) >= 4
    cat_names = [c.category_name for c in categories]
    assert "Display" in cat_names
    assert "Performance" in cat_names or "Processor & Memory" in cat_names
    assert "Battery" in cat_names or "Battery & Power" in cat_names
    
    # Check that at least some rows have numeric values for visual comparative bars
    has_numeric = False
    for group in categories:
        for spec in group.specs:
            if spec.num_a is not None and spec.num_b is not None:
                has_numeric = True
                assert spec.winner in ["a", "b", "tie"]
    assert has_numeric, "At least one spec must have numerical comparative values"

def test_generate_versus_comparison_full():
    """Verify end-to-end grounded comparison pipeline produces valid ChatResponse."""
    result = generate_versus_comparison(
        product_a_name="Apple iPad Pro 11",
        product_b_name="Samsung Galaxy Tab S9"
    )
    assert result.product_a is not None
    assert result.product_b is not None
    assert result.product_a.versus_score > 0
    assert result.product_b.versus_score > 0
    assert len(result.spec_categories) > 0
    assert result.verdict is not None
    assert len(result.verdict.executive_summary) > 10
    assert len(result.citations) >= 2
    assert "Side-by-Side Comparison Matrix" in result.response_markdown
