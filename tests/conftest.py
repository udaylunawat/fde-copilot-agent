"""
Pytest configuration and test fixtures for Best Buy Catalog Agent tests.
"""
import os
import sys

import pytest
from fastapi.testclient import TestClient

# Ensure root directory is on Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.src.config import settings
from backend.src.main import app


@pytest.fixture(autouse=True)
def set_test_env():
    """Configure settings for isolated testing."""
    settings.use_mock_data_fallback = True
    settings.environment = "testing"
    settings.enable_otel_tracing = False

@pytest.fixture
def client():
    """FastAPI test client fixture."""
    return TestClient(app)

@pytest.fixture
def sample_products():
    """Sample product dataset fixture."""
    return [
        {
            "sku": "TAB-APL-IPRO11-M4",
            "name": "Apple iPad Pro 11-inch (M4 Chip, 256GB, Wi-Fi) - Space Black",
            "brand": "Apple",
            "category": "Tablets",
            "price": 999.00,
            "originalPrice": 999.00,
            "rating": 4.8,
            "reviewCount": 1420,
            "shortDescription": "Ultra-thin iPad Pro powered by the Apple M4 chip with Ultra Retina XDR OLED.",
            "specifications": {
                "display": "11-inch Ultra Retina XDR Tandem OLED",
                "processor": "Apple M4",
                "ram": "8GB Unified Memory",
                "storage": "256GB NVMe SSD"
            }
        },
        {
            "sku": "TAB-SAM-GTS9-128",
            "name": "Samsung Galaxy Tab S9 (11-inch, 128GB, Wi-Fi with S-Pen) - Graphite",
            "brand": "Samsung",
            "category": "Tablets",
            "price": 799.99,
            "originalPrice": 849.99,
            "rating": 4.7,
            "reviewCount": 980,
            "shortDescription": "Premium 11-inch Dynamic AMOLED 2X Android tablet with included S-Pen.",
            "specifications": {
                "display": "11.0-inch Dynamic AMOLED 2X",
                "processor": "Qualcomm Snapdragon 8 Gen 2",
                "ram": "8GB LPDDR5X",
                "storage": "128GB UFS 4.0"
            }
        }
    ]
