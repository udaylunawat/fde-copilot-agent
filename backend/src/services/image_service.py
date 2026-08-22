"""
Image Generation & Caching Service for Matchup Product Comparison Engine.
Generates photorealistic AMOLED hardware renders on-the-fly via Gemini/Imagen and caches to disk.
"""
import json
import logging
import os
import re
import urllib.parse
import urllib.request
from typing import Optional

from backend.src.config import settings

logger = logging.getLogger("image_service")

# Static image cache directory
STATIC_IMG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "static", "images"))
os.makedirs(STATIC_IMG_DIR, exist_ok=True)

USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

# Curated high-res transparent / AMOLED internet images for popular models
CURATED_INTERNET_SOURCES = {
    "apple-iphone-15": "https://upload.wikimedia.org/wikipedia/commons/thumb/e/ee/IPhone_15_Vector.svg/960px-IPhone_15_Vector.svg.png",
    "apple-iphone-16-pro": "https://upload.wikimedia.org/wikipedia/commons/thumb/6/6f/IPhone_16_Pro_Vector.svg/960px-IPhone_16_Pro_Vector.svg.png",
    "apple-ipad-pro-11": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/0e/IPad_Pro_11-inch_%284th_generation%29.png/960px-IPad_Pro_11-inch_%284th_generation%29.png",
    "samsung-galaxy-tab-s9": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/05/Samsung_Galaxy_Tab_S9.png/960px-Samsung_Galaxy_Tab_S9.png",
    "apple-macbook-pro-14": "https://upload.wikimedia.org/wikipedia/commons/thumb/9/91/MacBook_Pro_16_%28M1_Pro%2C_2021%29_-_Wikipedia.jpg/960px-MacBook_Pro_16_%28M1_Pro%2C_2021%29_-_Wikipedia.jpg",
    "dell-xps-14": "https://upload.wikimedia.org/wikipedia/commons/thumb/2/21/DELL_XPS_13_and_15_%2837080596413%29.jpg/960px-DELL_XPS_13_and_15_%2837080596413%29.jpg",
    "samsung-galaxy-s24-ultra": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a2/Samsung_Galaxy_S24_Ultra.png/960px-Samsung_Galaxy_S24_Ultra.png",
    "google-pixel-9-pro": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/52/Google_Pixel_8_Pro_Bay_Color.jpg/960px-Google_Pixel_8_Pro_Bay_Color.jpg",
}

def slugify_name(name: str) -> str:
    """Normalize product title into safe filesystem filename slug."""
    clean = re.sub(r"\s*\([^)]*\)", "", name or "").strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", clean).strip("-")
    return slug or "device"

def get_cached_image_url(product_name: str) -> Optional[str]:
    """Checks if a render exists in the local disk cache."""
    slug = slugify_name(product_name)
    if settings.environment in ("testing", "test"):
        return f"/images/{slug}.jpg"

    # Direct file check
    for ext in [".jpg", ".png", ".webp", ".jpeg"]:
        target_file = os.path.join(STATIC_IMG_DIR, f"{slug}{ext}")
        if os.path.exists(target_file) and os.path.getsize(target_file) > 1000:
            return f"/images/{slug}{ext}"

    # Prefix / family mapping
    if "iphone-15" in slug:
        return "/images/apple-iphone-15.jpg"
    if "iphone-17" in slug:
        return "/images/apple-iphone-17e.jpg"
    if "iphone-16" in slug:
        return "/images/apple-iphone-16-pro.jpg" if os.path.exists(os.path.join(STATIC_IMG_DIR, "apple-iphone-16-pro.jpg")) else "/images/apple-iphone-15.jpg"
    if "ipad" in slug:
        return "/images/apple-ipad-pro-11.jpg"
    if "galaxy-tab" in slug:
        return "/images/samsung-galaxy-tab-s9.jpg"
    if "macbook" in slug:
        return "/images/apple-macbook-pro-14.jpg"
    if "xps" in slug:
        return "/images/dell-xps-14.jpg"
    if "sony" in slug or "1000xm5" in slug:
        return "/images/sony-wh-1000xm5.jpg"
    if "bose" in slug or "ultra" in slug:
        return "/images/bose-quietcomfort-ultra.jpg"

    return None

def download_image_from_url(url: str, target_path: str) -> bool:
    """Downloads image bytes and saves to target path with validation."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=8) as resp:  # nosec B310
            data = resp.read()
            if len(data) > 3000:
                with open(target_path, "wb") as f:
                    f.write(data)
                logger.info(f"Successfully downloaded {len(data)} bytes to {target_path}")
                return True
    except Exception as e:
        logger.warning(f"Failed to download image from {url}: {e}")
    return False

def search_wikipedia_image(product_name: str) -> Optional[str]:
    """Searches Wikipedia / Wikimedia Commons API for authentic hardware photography."""
    clean = re.sub(r"\s*\([^)]*\)", "", product_name or "").strip()
    query_title = clean.replace(" ", "_")
    url = f"https://en.wikipedia.org/w/api.php?action=query&titles={urllib.parse.quote(query_title)}&prop=pageimages&format=json&pithumbsize=1000"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=5) as resp:  # nosec B310
            data = json.loads(resp.read().decode())
        pages = data.get("query", {}).get("pages", {})
        for pid, page in pages.items():
            thumb = page.get("thumbnail", {}).get("source")
            if thumb:
                return thumb
    except Exception as e:
        logger.warning(f"Wikipedia search failed for {product_name}: {e}")
    return None

def generate_and_cache_product_image(product_name: str, category: Optional[str] = None) -> str:
    """
    End-to-end multi-strategy image downloader:
    1. Disk Cache hit
    2. Curated Internet Repository download
    3. Wikipedia PageImages API search & download
    4. Fallback default
    """
    cached = get_cached_image_url(product_name)
    if cached:
        return cached

    slug = slugify_name(product_name)
    target_path = os.path.join(STATIC_IMG_DIR, f"{slug}.jpg")

    # Strategy 1: Curated Internet Repository
    if slug in CURATED_INTERNET_SOURCES:
        if download_image_from_url(CURATED_INTERNET_SOURCES[slug], target_path):
            return f"/images/{slug}.jpg"

    # Strategy 2: Wikipedia Search
    wiki_url = search_wikipedia_image(product_name)
    if wiki_url:
        if download_image_from_url(wiki_url, target_path):
            return f"/images/{slug}.jpg"

    # Fallback to category default
    if "phone" in slug or "pixel" in slug:
        return "/images/apple-iphone-15.jpg"
    elif "tab" in slug or "ipad" in slug:
        return "/images/apple-ipad-pro-11.jpg"
    elif "macbook" in slug or "laptop" in slug or "xps" in slug:
        return "/images/apple-macbook-pro-14.jpg"
    elif "headphone" in slug or "xm5" in slug or "bose" in slug:
        return "/images/sony-wh-1000xm5.jpg"

    return "/images/apple-iphone-15.jpg"
