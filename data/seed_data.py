#!/usr/bin/env python3
"""
Large-Scale Multi-Source Catalog Ingestion Pipeline.
Enriches Best Buy Catalog with:
1. Flagship Curated 2024-2026 Electronics (sample_catalog.json)
2. GSMArena Open Dataset (11,936 Smartphones & Tablets)
3. Laptop Specs Dataset (1,303 Comprehensive Laptops)

Total Catalog Size: 13,250+ products loaded into Google BigQuery catalog.products.
"""
import os
import io
import csv
import json
import re
import hashlib
import urllib.request
import subprocess
from datetime import datetime, timezone

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "bestbuy-catalog-agent")
DATASET_ID = os.getenv("BIGQUERY_DATASET", "catalog")
TABLE_ID = os.getenv("BIGQUERY_TABLE", "products")

GSMARENA_URL = "https://raw.githubusercontent.com/AlbertHunduza/Smartphone-Project/main/GSMArena.csv"
LAPTOP_URL = "https://raw.githubusercontent.com/MainakRepositor/Datasets/master/laptop_price.csv"

def clean_brand(brand_raw: str, model: str) -> str:
    b = brand_raw.split("\n")[0].strip() if brand_raw else ""
    b = re.sub(r"\d+\s+devices", "", b).strip()
    if not b or b.lower() == "null":
        first_word = model.split()[0] if model else "Generic"
        return first_word
    return b

def parse_gsm_price(val: str, model: str) -> float:
    if not val or val == "null":
        m_lower = model.lower()
        if "iphone" in m_lower or "pro max" in m_lower or "ultra" in m_lower or "fold" in m_lower:
            return 1199.99
        elif "pro" in m_lower or "plus" in m_lower:
            return 899.99
        elif "tab" in m_lower or "pad" in m_lower:
            return 649.99
        return 399.99

    val_clean = val.replace(",", "").replace("$", "")
    nums = re.findall(r"\d+(?:\.\d+)?", val_clean)
    if nums:
        try:
            p = float(nums[0])
            if "EUR" in val:
                p = p * 1.08
            elif "GBP" in val:
                p = p * 1.28
            elif "INR" in val or p > 5000:
                p = p / 83.0
            return max(49.99, round(p, 2))
        except ValueError:
            pass
    return 399.99

def fetch_and_transform_data() -> list[dict]:
    all_products = []
    seen_skus = set()
    current_dir = os.path.dirname(os.path.abspath(__file__))

    # 1. Ingest Curated Flagships (2024-2026 Core Benchmark items)
    catalog_path = os.path.join(current_dir, "sample_catalog.json")
    if os.path.exists(catalog_path):
        with open(catalog_path, "r", encoding="utf-8") as f:
            flagships = json.load(f)
        for p in flagships:
            sku = p["sku"]
            seen_skus.add(sku)
            all_products.append({
                "sku": sku,
                "name": p["name"],
                "brand": p["brand"],
                "category": p["category"],
                "price": float(p["price"]),
                "originalPrice": float(p["originalPrice"]) if p.get("originalPrice") is not None else float(p["price"]),
                "rating": float(p.get("rating", 4.8)),
                "reviewCount": int(p.get("reviewCount", 500)),
                "shortDescription": p.get("shortDescription", ""),
                "longDescription": p.get("longDescription", ""),
                "specifications": json.dumps(p.get("specifications", {})),
                "updated_at": datetime.now(timezone.utc).isoformat()
            })
        print(f"📦 [Source 1] Loaded {len(flagships)} flagship products.")

    # 2. Fetch & Ingest GSMArena Open Dataset (Smartphones & Tablets)
    print(f"🌐 [Source 2] Fetching GSMArena dataset from {GSMARENA_URL}...")
    try:
        req = urllib.request.Request(GSMARENA_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            lines = resp.read().decode("utf-8", errors="ignore")
        gsm_rows = list(csv.DictReader(io.StringIO(lines)))
        gsm_count = 0

        for r in gsm_rows:
            model = r.get("Model", "").strip()
            if not model or model == "null":
                continue
            brand = clean_brand(r.get("Brands", ""), model)
            is_tablet = any(w in model.lower() for w in ["tab", "pad", "matepad", "mediapad"])
            category = "Tablets" if is_tablet else "Smartphones"
            price = parse_gsm_price(r.get("Price", "") or r.get("Approx Price", ""), model)
            
            sku_num = abs(int(hashlib.md5(f"{brand}_{model}".encode()).hexdigest(), 16)) % 9000000 + 1000000
            sku = f"GSM-{sku_num}"
            if sku in seen_skus:
                continue
            seen_skus.add(sku)

            spec = {
                "display": f"{r.get('Display Size', '')} {r.get('Display Type', '')} ({r.get('Display Resolution', '')})".strip(),
                "chipset": r.get("Chipset", "") if r.get("Chipset") != "null" else "",
                "processor": r.get("CPU", "") if r.get("CPU") != "null" else "",
                "graphics": r.get("GPU", "") if r.get("GPU") != "null" else "",
                "ram_storage": r.get("Internal Storage", "") if r.get("Internal Storage") != "null" else "",
                "main_camera": r.get("Camera", "") if r.get("Camera") != "null" else "",
                "battery": r.get("Battery", "") if r.get("Battery") != "null" else "",
                "charging": r.get("Charging", "") if r.get("Charging") != "null" else "",
                "operating_system": r.get("Operating Software", "") if r.get("Operating Software") != "null" else "",
                "weight": r.get("Weight", "") if r.get("Weight") != "null" else "",
                "ip_rating": r.get("IP Rating", "") if r.get("IP Rating") != "null" else ""
            }
            spec = {k: v for k, v in spec.items() if v}

            all_products.append({
                "sku": sku,
                "name": model,
                "brand": brand,
                "category": category,
                "price": price,
                "originalPrice": round(price * 1.08, 2),
                "rating": 4.4,
                "reviewCount": 120,
                "shortDescription": f"{model} featuring {spec.get('display', 'touchscreen display')} and {spec.get('processor', 'multicore processor')}.",
                "longDescription": f"{model} by {brand}. Equipped with {spec.get('display', '')} display, {spec.get('processor', '')}, {spec.get('ram_storage', '')} memory, and {spec.get('battery', '')} battery.",
                "specifications": json.dumps(spec),
                "updated_at": datetime.now(timezone.utc).isoformat()
            })
            gsm_count += 1

        print(f"📱 [Source 2] Ingested {gsm_count} mobile devices from GSMArena.")
    except Exception as e:
        print(f"⚠️ [Source 2 Warning] Failed to fetch GSMArena dataset: {e}")

    # 3. Fetch & Ingest Laptop Specs Dataset (1,303 Laptops)
    print(f"🌐 [Source 3] Fetching Laptop Specs dataset from {LAPTOP_URL}...")
    try:
        req_lap = urllib.request.Request(LAPTOP_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req_lap, timeout=30) as resp:
            lap_lines = resp.read().decode("latin-1")
        lap_rows = list(csv.DictReader(io.StringIO(lap_lines)))
        lap_count = 0

        for r in lap_rows:
            company = r.get("Company", "Brand").strip()
            product = r.get("Product", "Laptop").strip()
            name = f"{company} {product}"
            inches = r.get("Inches", "")
            res = r.get("ScreenResolution", "")
            cpu = r.get("Cpu", "")
            ram = r.get("Ram", "")
            storage = r.get("Memory", "")
            gpu = r.get("Gpu", "")
            opsys = r.get("OpSys", "Windows")
            weight = r.get("Weight", "")

            try:
                price_eur = float(r.get("Price_euros", 999.0))
                price_usd = round(price_eur * 1.08, 2)
            except ValueError:
                price_usd = 999.00

            sku_num = abs(int(hashlib.md5(f"{company}_{product}_{cpu}_{ram}".encode()).hexdigest(), 16)) % 9000000 + 1000000
            sku = f"LAP-{sku_num}"
            if sku in seen_skus:
                continue
            seen_skus.add(sku)

            spec = {
                "processor": cpu,
                "ram": ram,
                "storage": storage,
                "graphics": gpu,
                "display": f"{inches}\" {res}".strip(),
                "operating_system": opsys,
                "weight": weight,
                "type": r.get("TypeName", "Laptop")
            }
            spec = {k: v for k, v in spec.items() if v}

            all_products.append({
                "sku": sku,
                "name": f"{name} {inches}\" ({cpu}, {ram}, {storage})",
                "brand": company,
                "category": "Laptops",
                "price": price_usd,
                "originalPrice": round(price_usd * 1.10, 2),
                "rating": 4.5,
                "reviewCount": 210,
                "shortDescription": f"{company} {product} {r.get('TypeName', 'Laptop')} with {cpu}, {ram} RAM, {storage} SSD/HDD, and {gpu}.",
                "longDescription": f"{name} is a high-performance {r.get('TypeName', 'Laptop')} featuring a {inches}\" {res} display, powered by {cpu} and {gpu} with {ram} system memory and {storage} storage.",
                "specifications": json.dumps(spec),
                "updated_at": datetime.now(timezone.utc).isoformat()
            })
            lap_count += 1

        print(f"💻 [Source 3] Ingested {lap_count} laptops from open dataset.")
    except Exception as e:
        print(f"⚠️ [Source 3 Warning] Failed to fetch Laptop dataset: {e}")

    return all_products

def generate_jsonl_and_load():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    schema_path = os.path.join(current_dir, "schema.json")
    jsonl_path = os.path.join(current_dir, "products.jsonl")

    products = fetch_and_transform_data()

    print(f"💾 Writing {len(products)} enriched products to {jsonl_path}...")
    with open(jsonl_path, "w", encoding="utf-8") as out:
        for p in products:
            out.write(json.dumps(p) + "\n")

    print(f"✅ Generated {len(products)} products in JSONL format ({os.path.getsize(jsonl_path) / (1024*1024):.2f} MB).")

    # Load to BigQuery
    full_table = f"{PROJECT_ID}:{DATASET_ID}.{TABLE_ID}"
    print(f"🚀 Loading {len(products)} records into BigQuery table `{PROJECT_ID}.{DATASET_ID}.{TABLE_ID}`...")
    
    # Truncate existing table
    subprocess.run(["bq", "query", "--use_legacy_sql=false", f"TRUNCATE TABLE `{PROJECT_ID}.{DATASET_ID}.{TABLE_ID}`"], check=False)
    
    # Execute native bq load with schema
    cmd = [
        "bq", "load",
        f"--project_id={PROJECT_ID}",
        "--source_format=NEWLINE_DELIMITED_JSON",
        "--replace",
        full_table,
        jsonl_path,
        schema_path
    ]
    res = subprocess.run(cmd)
    if res.returncode == 0:
        print(f"🎉 Successfully loaded {len(products)} enriched products into BigQuery ({full_table})!")
    else:
        print(f"⚠️ bq load failed with return code {res.returncode}")

if __name__ == "__main__":
    generate_jsonl_and_load()
