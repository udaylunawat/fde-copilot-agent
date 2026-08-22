"""
Unit tests for Image Generation and Caching Service.
"""
import os
from unittest.mock import MagicMock, patch

from backend.src.services.image_service import (
    download_image_from_url,
    generate_and_cache_product_image,
    get_cached_image_url,
    search_wikipedia_image,
    slugify_name,
)


def test_slugify_name():
    """Verify title normalization into safe slug string."""
    assert slugify_name("Apple iPhone 15 (128GB, Yellow)") == "apple-iphone-15"
    assert slugify_name("Sony PlayStation 5 Slim 1TB") == "sony-playstation-5-slim-1tb"
    assert slugify_name("") == "device"

def test_get_cached_image_url():
    """Verify disk cache lookup."""
    url = get_cached_image_url("Apple iPhone 15")
    assert url is not None
    assert "iphone" in url

@patch("urllib.request.urlopen")
def test_download_image_from_url_success(mock_urlopen, tmp_path):
    """Verify download_image_from_url saves valid bytes."""
    mock_resp = MagicMock()
    mock_resp.read.return_value = b"x" * 4000
    mock_resp.__enter__.return_value = mock_resp
    mock_urlopen.return_value = mock_resp

    target = os.path.join(tmp_path, "test.jpg")
    success = download_image_from_url("https://example.com/test.jpg", target)
    assert success is True
    assert os.path.exists(target)

@patch("urllib.request.urlopen")
def test_search_wikipedia_image(mock_urlopen):
    """Verify Wikipedia API image search."""
    mock_resp = MagicMock()
    mock_resp.read.return_value = b'{"query": {"pages": {"123": {"thumbnail": {"source": "https://upload.wikimedia.org/test.png"}}}}}'
    mock_resp.__enter__.return_value = mock_resp
    mock_urlopen.return_value = mock_resp

    thumb = search_wikipedia_image("iPhone 15")
    assert thumb == "https://upload.wikimedia.org/test.png"

def test_generate_and_cache_product_image():
    """Verify generate_and_cache_product_image returns valid image path."""
    img = generate_and_cache_product_image("Apple iPhone 15", "Smartphones")
    assert img.startswith("/images/")
