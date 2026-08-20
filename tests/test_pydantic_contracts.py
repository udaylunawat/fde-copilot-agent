import pytest
from backend.src.models.schemas import (
    ComparisonRequest,
    ProductSpecRecord,
    CatalogJoinResult,
    VersusScoreBreakdown,
    RadarPoint,
    VersusVerdict,
    VerificationResult,
    ChatResponse
)

def test_product_spec_record_validation():
    data = {
        "sku": "6578901",
        "name": "Apple iPad Pro 11-inch M4",
        "brand": "Apple",
        "category_id": "Computers > Tablets",
        "price": 999.99,
        "regular_price": 999.99,
        "on_sale": False,
        "specifications": {"processor": "M4", "ram": "8GB", "display": "Tandem OLED"},
        "in_stock": True
    }
    record = ProductSpecRecord(**data)
    assert record.sku == "6578901"
    assert record.price == 999.99
    assert record.specifications["processor"] == "M4"

def test_catalog_join_result():
    prod = ProductSpecRecord(
        sku="6578901",
        name="Apple iPad Pro 11-inch M4",
        brand="Apple",
        category_id="Computers > Tablets",
        price=999.99,
        regular_price=999.99,
        specifications={"processor": "M4"}
    )
    join_res = CatalogJoinResult(
        matched_products=[prod],
        unmatched_queries=["mythical tablet"],
        requested_attributes=["price", "processor"]
    )
    assert len(join_res.matched_products) == 1
    assert join_res.unmatched_queries == ["mythical tablet"]

def test_radar_point_schema():
    point = RadarPoint(axis="Display", score_a=95.0, score_b=88.5)
    assert point.axis == "Display"
    assert point.score_a == 95.0
